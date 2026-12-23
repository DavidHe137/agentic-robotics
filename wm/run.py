import concurrent.futures as cf
import json
import os
import random
import re
import sys
import threading
import time
from pathlib import Path

import numpy as np
import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.completers import TokensWithLogprobs
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks, trajectory_to_data
from tinker_cookbook.rl.types import Trajectory, Transition

from env import Lift

C = {
    "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free", "rank": 32, "lr": 2e-4, "effort": 0.5, "temperature": 1.0,
    "max_tokens": 8192, "max_actions": 8, "parallel": 12, "seed": 0, "push": "",
    "target": "none", "schedule": "stage", "steps": 60, "wm_steps": 30, "batch": 32, "eval_every": 30,
    "demo_seeds": "1000:1100", "wm_seeds": "5000:5800", "eval_seeds": "400:600", "probe_seeds": "9000:9050", "noise_frac": 0.5, "noise_cm": 4.0,
}
C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
OUT = Path(sys.argv[1])
END = 200006
AXES = "Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up."
SYSTEM = f"""You control a Franka robot arm with a parallel gripper. Task: pick up the red cube and lift it.
Each turn you see two camera images (first the front camera, then the wrist camera) and the gripper's tool point in cm, where z is the height above the table.
{AXES}
Reply with one JSON action on the last line: {{"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}}. The arm moves by (dx, dy, dz), then sets the gripper.
The episode ends when the task is done, or after {C["max_actions"]} actions."""
WM_SYSTEM = f"""You see a Franka robot arm with a parallel gripper at a table, from two cameras (first the front camera, then the wrist camera), with the gripper's tool point in cm, where z is the height above the table.
{AXES}
An action {{"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}} moves the arm by (dx, dy, dz), then sets the gripper.
Answer the question with one JSON object on the last line."""
ASK = {
    "next": 'What is the state after this action? Answer {"tool": [x, y, z], "width": cm, "red cube": [x, y, z]}.',
    "next_robot": 'Where is the tool point after this action? Answer {"tool": [x, y, z]}.',
    "now": 'What is the state before this action? Answer {"tool": [x, y, z], "width": cm, "red cube": [x, y, z]}.',
}
LOCK = threading.Lock()
TL = threading.local()
PROBES = []
POOL = cf.ThreadPoolExecutor(C["parallel"])
SAMPLE_POOL = cf.ThreadPoolExecutor(64)
TOK = tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini")
RENDERER = renderers.get_renderer("tml_v0", TOK)


def seeds(s):
    a, b = map(int, s.split(":"))
    return list(range(a, b))


def out(name, row):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    if name in ("summary.jsonl", "train.jsonl"):
        print(json.dumps(row), flush=True)


def push():
    if C["push"]:
        os.system(f"cd {OUT.parent.parent} && git add {OUT.parent.name}/{OUT.name} && git commit -qm progress && (git push -q origin HEAD:{C['push']} || "
                  f"(git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))")


def env():
    if not hasattr(TL, "env"):
        TL.env = Lift()
    return TL.env


def user_msg(o, prefix, suffix=""):
    s = o["state"]
    text = f"{prefix}Tool point: x={s['x']} y={s['y']} z={s['z']} cm. Gripper {s['gripper']}, width {s['width']} cm.{suffix}"
    return {"role": "user", "content": [{"type": "image", "image": im} for im in o["images"]] + [{"type": "text", "text": text}]}


def parse(text):
    for m in reversed(re.findall(r"\{[^{}]*\}", text)):
        try:
            return json.loads(m)
        except ValueError:
            continue


def parse_action(text):
    try:
        a = parse(text)
        return {**{k: float(a.get(k, 0)) for k in ("dx", "dy", "dz")}, "gripper": a.get("gripper", "open")}
    except (AttributeError, TypeError, ValueError):
        return None


def answer_tokens(a):
    return [200001, 200008, 200010, 200001, 200004] + TOK.encode(json.dumps(a), add_special_tokens=False) + [200010, END]


def sample(sampler, prompt):
    params = tinker.SamplingParams(max_tokens=C["max_tokens"], temperature=C["temperature"], stop=RENDERER.get_stop_sequences())
    for attempt in range(8):
        try:
            toks = list(sampler.sample(prompt, 1, params).result(timeout=900).sequences[0].tokens)
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            if attempt == 7:
                raise
            time.sleep(2 ** attempt)
    content = RENDERER.parse_response(toks)[0]["content"]
    if isinstance(content, str):
        return toks, content, ""
    return toks, *("".join(c.get(k, "") for c in content if c.get("type") == k) for k in ("text", "thinking"))


def episode(sampler, seed):
    expert = sampler is None
    rng = random.Random(seed)
    noise = expert and rng.random() < C["noise_frac"]
    with LOCK:
        o = env().reset(seed)
    msgs = [{"role": "system", "content": SYSTEM}, user_msg(o, "Action 1. ")]
    turns, log = [], []
    st = {"seed": seed, "success": False, "actions": 0, "gen_tokens": 0, "parse_fail": 0}
    for k in range(C["max_actions"]):
        prompt = RENDERER.build_generation_prompt(msgs, effort=C["effort"])
        if turns and turns[-1][1][-1] == END:
            new = _flatten_chunks(prompt.chunks)
            ends = [i for i, x in enumerate(new) if x == END]
            p, s = turns[-1][:2]
            prompt = _flat_ob_to_model_input(_flatten_chunks(p.chunks) + s + new[ends[len(turns) - 1] + 1:])
        if expert:
            with LOCK:
                a = env().expert()
            if noise and k == 0:
                a = {**a, **{d: round(a[d] + rng.gauss(0, C["noise_cm"]), 1) for d in ("dx", "dy")}}
            toks, text, thinking = answer_tokens(a), json.dumps(a), ""
        else:
            toks, text, thinking = sample(sampler, prompt)
            a = parse_action(text) or parse_action(thinking[-400:])
        turns.append((prompt, toks, noise and k == 0))
        st["gen_tokens"] += len(toks)
        st["actions"] += 1
        with LOCK:
            cube = env().obs["cube_pos"] - env().obs["robot0_eef_pos"]
        log.append({"state": o["state"], "cube_rel": [round(float(v) * 100, 1) for v in cube], "thinking": thinking[-600:], "text": text[-300:], "action": a})
        if a is None:
            st["parse_fail"] += 1
            a = {"dx": 0.0, "dy": 0.0, "dz": 0.0, "gripper": o["state"]["gripper"].replace("closed", "close")}
        with LOCK:
            o = env().step(a)
        if o["success"]:
            st["success"] = True
            break
        msgs += [{"role": "assistant", "content": text}, user_msg(o, f"Action {k + 2}. ")]
    return st, turns, log


def to_datum(turns):
    tr = [Transition(ob=p, ac=TokensWithLogprobs(t, [0.0] * len(t)), reward=0.0, episode_done=False) for p, t, _ in turns]
    d, = trajectory_to_data(Trajectory(tr, tinker.ModelInput.empty()), 1.0, include_provenance=False)
    w = d.loss_fn_inputs["mask"].tolist()
    for p, t, masked in turns:
        if masked:
            w[p.length - 1:p.length - 1 + len(t)] = [0.0] * len(t)
    return tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": d.loss_fn_inputs["target_tokens"], "weights": w})


def transitions(seed):
    rng = np.random.default_rng(seed)
    rows = []
    with LOCK:
        e = env()
        tz = e.table_z()

        def state():
            s = e.state()
            return {"tool": [s["x"], s["y"], s["z"]], "width": s["width"],
                    "red cube": [round(float(v) * 100, 1) for v in e.obs["cube_pos"] - [0, 0, tz]]}

        def step(a):
            e.images = list
            e.step(a)
            del e.images
            return {"state": e.state(), "images": e.images()}

        def go(p, g):
            return step({**dict(zip(("dx", "dy", "dz"), (p - e.obs["robot0_eef_pos"]) * 100)), "gripper": g})

        def record(kind, o, d, g):
            a = {**{k: round(float(v), 1) for k, v in zip(("dx", "dy", "dz"), d)}, "gripper": g}
            before = state()
            o2 = step(a)
            rows.append({"sim": "robosuite", "task": "Lift", "seed": seed, "kind": kind, "obs": o, "action": a, "now": before, "next": state()})
            return o2

        grip = lambda p: "close" if rng.random() < p else "open"
        height = lambda: e.obs["robot0_eef_pos"][2] - tz
        e.reset(seed)
        o = go(np.array([*rng.uniform(-0.18, 0.18, 2), tz + rng.uniform(0.08, 0.28)]), grip(0.3))
        target = np.array([*rng.uniform(-0.18, 0.18, 2), tz + rng.uniform(0.08, 0.28)])
        if seed % 3 == 0:
            record("free", o, (target - e.obs["robot0_eef_pos"]) * 100, grip(0.3))
        go(e.obs["robot0_eef_pos"], "open")
        c = e.obs["cube_pos"]
        o = go(c + [*rng.normal(0, 0.015, 2), rng.uniform(0.05, 0.12)], "open")
        o = record("close", o, [*rng.normal(0, 1.0, 2), (rng.uniform(0.01, 0.03) - height()) * 100], grip(0.85))
        record("carry", o, [*rng.uniform(-8, 8, 2), rng.uniform(2, 15)], grip(0.8))
        go(e.obs["robot0_eef_pos"] + [0, 0, 0.12], "open")
        c, th = e.obs["cube_pos"], rng.uniform(0, 2 * np.pi)
        side = c - rng.uniform(0.07, 0.09) * np.array([np.cos(th), np.sin(th), 0])
        go(side + [0, 0, 0.12], "close")
        o = go(np.array([*side[:2], tz + 0.02]), "close")
        th += rng.normal(0, 0.3)
        record("push", o, [*(rng.uniform(4, 16) * np.array([np.cos(th), np.sin(th)])), 0.0], "close")
    return rows


def wm_msgs(r, target):
    return [{"role": "system", "content": WM_SYSTEM}, user_msg(r["obs"], "", f" Action: {json.dumps(r['action'])}. {ASK[target]}")]


def wm_answer(r, target):
    a = r["now" if target == "now" else "next"]
    return {k: a[k] for k in (("tool",) if target == "next_robot" else a)}


def probe(sampler, tag, target):
    if not PROBES:
        PROBES.extend(r for x in POOL.map(transitions, seeds(C["probe_seeds"])) for r in x)
    rows = PROBES

    def one(r):
        toks, text, thinking = sample(sampler, RENDERER.build_generation_prompt(wm_msgs(r, target), effort=C["effort"]))
        return len(toks), parse(text) or parse(thinking[-400:])

    res = list(SAMPLE_POOL.map(one, rows))
    err = {}
    for r, (n, p) in zip(rows, res):
        truth = wm_answer(r, target)
        out(f"probe_{tag}_{target}.jsonl", {**{k: r[k] for k in ("seed", "kind", "action", "now", "next")}, "pred": p, "gen_tokens": n})
        moved = "moved" if np.linalg.norm(np.subtract(r["next"]["red cube"], r["now"]["red cube"])) > 1 else "still"
        for k in ("tool", "red cube"):
            try:
                v = float(np.linalg.norm(np.subtract(p[k], truth[k], dtype=float)))
            except (KeyError, TypeError, ValueError):
                continue
            err.setdefault(k, []).append(v)
            if k == "red cube":
                err.setdefault("cube_" + moved, []).append(v)
                err.setdefault("copy_" + moved, []).append(float(np.linalg.norm(np.subtract(r["now"][k], truth[k]))))
    out("summary.jsonl", {"probe": tag, "target": target, "n": len(rows), "gen_tokens": round(sum(n for n, _ in res) / len(res)),
                          **{f"{k}_median_cm": round(float(np.median(v)), 2) for k, v in err.items()}, **{f"{k}_n": len(v) for k, v in err.items()}})
    push()


def evaluate(sampler, tag):
    res = list(POOL.map(lambda s: episode(sampler, s), seeds(C["eval_seeds"])))
    for st, _, lg in res:
        out(f"eval_{tag}.jsonl", {**st, "log": lg})
    st = [s for s, _, _ in res]
    first = np.array([np.abs(np.subtract([lg[0]["action"][k] for k in ("dx", "dy")], lg[0]["cube_rel"][:2])) for _, _, lg in res if lg[0]["action"]])
    out("summary.jsonl", {"eval": tag, "success": sum(s["success"] for s in st), "n": len(st), "first_move_mae_xy_cm": first.mean(0).round(2).tolist(),
                          **{k: round(sum(s[k] for s in st) / len(st), 2) for k in ("gen_tokens", "actions", "parse_fail")}})
    push()


def main():
    t0 = time.time()
    out("config.jsonl", C)
    push()
    service = tinker.ServiceClient()
    probes = ["next", "now"] if C["target"] == "none" else sorted({C["target"], "next", "now"})
    if not C["steps"]:
        sampler = service.create_sampling_client(base_model=C["model"])
        for t in probes:
            probe(sampler, "base", t)
        evaluate(sampler, "base")
        service.close("success")
        return
    trainer = service.create_lora_training_client(base_model=C["model"], rank=C["rank"], seed=C["seed"])
    demos = list(POOL.map(lambda s: episode(None, s), seeds(C["demo_seeds"])))
    data = [to_datum(turns) for st, turns, _ in demos if st["success"]]
    wm = []
    if C["target"] != "none":
        def scene(s):
            return [(to_datum([(RENDERER.build_generation_prompt(wm_msgs(r, C["target"]), effort=C["effort"]), answer_tokens(wm_answer(r, C["target"])), False)]),
                     bool(np.linalg.norm(np.subtract(r["next"]["red cube"], r["now"]["red cube"])) > 1), {k: v for k, v in r.items() if k != "obs"} | {"state": r["obs"]["state"]}) for r in transitions(s)]
        rows = [x for xs in POOL.map(scene, seeds(C["wm_seeds"])) for x in xs]
        wm = [d for d, _, _ in rows]
        for _, _, r in rows:
            out("transitions.jsonl", r)
        out("summary.jsonl", {"transitions": len(wm), "cube_moved": sum(m for _, m, _ in rows), "tokens": sum(d.model_input.length for d in wm)})
    out("summary.jsonl", {"demos": len(data), "demo_tokens": sum(d.model_input.length for d in data), "t": round(time.time() - t0)})
    push()
    order, trained = [], {"action": 0, "wm": 0}
    rng = random.Random(1000 + C["seed"])

    def wm_batch(budget):
        batch = []
        while sum(d.model_input.length for d in batch) < budget:
            if not order:
                order.extend(rng.sample(range(len(wm)), len(wm)))
            batch.append(wm[order.pop()])
        return batch

    for k in range(C["steps"]):
        batch = [("action", d) for d in random.Random(k + 10000 * C["seed"]).sample(data, C["batch"])]
        budget = sum(d.model_input.length for _, d in batch)
        if wm and C["schedule"] == "mix":
            batch = batch[:C["batch"] // 2]
            batch += [("wm", d) for d in wm_batch(budget - sum(d.model_input.length for _, d in batch))]
        elif wm and k < C["wm_steps"]:
            batch = [("wm", d) for d in wm_batch(budget)]
        fb = [trainer.forward_backward([d], loss_fn="cross_entropy") for _, d in batch]
        step = trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8))
        loss, weight = {}, {}
        for (kind, d), f in zip(batch, fb):
            loss[kind] = loss.get(kind, 0) + f.result(timeout=14400).metrics["loss:sum"]
            weight[kind] = weight.get(kind, 0) + sum(d.loss_fn_inputs["weights"].tolist())
            trained[kind] += d.model_input.length
        step.result(timeout=14400)
        out("train.jsonl", {"step": k + 1, **{f"loss_{q}": round(loss[q] / weight[q], 4) for q in loss}, "datums": len(batch), "trained_tokens": dict(trained), "t": round(time.time() - t0)})
        if k + 1 == C["steps"] or (k + 1) % C["eval_every"] == 0:
            sampler = trainer.save_weights_and_get_sampling_client()
            for t in probes:
                probe(sampler, f"step{k + 1}", t)
            if k + 1 == C["steps"] or not wm or C["schedule"] == "mix":
                evaluate(sampler, f"step{k + 1}")
    out("summary.jsonl", {"sampler_ckpt": trainer.save_weights_for_sampler(name="final", ttl_seconds=14 * 86400).result().path, "t": round(time.time() - t0)})
    push()
    service.close("success")


if __name__ == "__main__":
    main()
