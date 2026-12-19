import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import random
import re
import sys
import threading
import time
from pathlib import Path

import tinker
import torch
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.completers import TokensWithLogprobs
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks, trajectory_to_data
from tinker_cookbook.rl.types import Trajectory, Transition

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lift"))
from env import INSTRUCTIONS, PP, TASK, YAW, Lift

C = {
    "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free",
    "effort": 0.5, "temperature": 1.0, "max_tokens": 8192, "max_actions": 8, "parallel": 16,
    "eval_seeds": "0:50", "sft_seeds": "1000:1100", "sft_steps": 0, "sft_batch": 32, "sft_lr": 2e-4,
    "rl_seeds": "2000:2100", "rl_steps": 0, "group": 8, "groups": 4, "lr": 4e-5, "rank": 32,
    "load": "", "eval_every": 0, "algo": "grpo", "feedback": "sim", "topk": 20, "probe": 16, "push": "", "demo_parallel": 1, "noise_frac": 0.0, "noise_cm": 4.0, "noise_turns": 1,
}
C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
OUT = Path(sys.argv[1])
END = 200006
SYSTEM = """You control a Franka robot arm with a parallel gripper. Task: %s.
Each turn you see two camera images (first the front camera, then the wrist camera) and the gripper's tool point in cm, where z is the height above the table.
Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up.
Reply with one JSON action on the last line: {"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}. The arm moves by (dx, dy, dz), then sets the gripper.
The episode ends when the task is done, or after %d actions."""
LOCK = threading.Lock()
TL = threading.local()
POOL = cf.ThreadPoolExecutor(C["parallel"])
WB = None
SFT_STEP = [0]
TOK = tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini")
RENDERER = renderers.get_renderer("tml_v0", TOK)
JSON_RE = re.compile(r"\{[^{}]*\}")


def seeds(s):
    a, b = map(int, s.split(":"))
    return list(range(a, b))


def obs_msg(o, k):
    s = o["state"]
    text = f"Action {k}. Tool point: x={s['x']} y={s['y']} z={s['z']} cm" + (f", yaw={s['yaw']} deg" if YAW else "") + \
        f". Gripper {s['gripper']}, width {s['width']} cm."
    return {"role": "user", "content": [{"type": "image", "image": o["images"][0]}, {"type": "image", "image": o["images"][1]},
                                        {"type": "text", "text": text}]}


def parse(text):
    for m in reversed(JSON_RE.findall(text)):
        try:
            a = json.loads(m)
            return {"dx": float(a.get("dx", 0)), "dy": float(a.get("dy", 0)), "dz": float(a.get("dz", 0)),
                    "gripper": a.get("gripper", "open"), **({"dyaw": float(a.get("dyaw", 0))} if YAW else {})}
        except Exception:
            continue
    return None


def expert_tokens(a):
    text = json.dumps(a)
    return [200001, 200008, 200010, 200001, 200004] + TOK.encode(text, add_special_tokens=False) + [200010, END]


def episode(sampler, seed, expert=False):
    with LOCK:
        if not hasattr(TL, "env"):
            TL.env = Lift()
        env = TL.env
        o = env.reset(seed)
    system = SYSTEM % (INSTRUCTIONS[TASK], C["max_actions"])
    if YAW:
        system = system.replace('"gripper": "open" or "close"}', '"dyaw": degrees, "gripper": "open" or "close"}').replace(
            "The arm moves by (dx, dy, dz)", "The arm moves by (dx, dy, dz) and turns the gripper by dyaw about the vertical axis")
    msgs = [{"role": "system", "content": system}, obs_msg(o, 1)]
    turns, log, noisy = [], [], []
    rng = random.Random(seed)
    noise = expert and rng.random() < C["noise_frac"]
    nk = rng.randrange(C["noise_turns"])
    st = {"seed": seed, "success": False, "actions": 0, "gen_tokens": 0, "prompt_tokens": 0, "cache_hit": 0, "parse_fail": 0,
          "sample_s": 0.0}
    for k in range(C["max_actions"]):
        prompt = RENDERER.build_generation_prompt(msgs, effort=C["effort"])
        if turns and turns[-1][1][-1] == END:
            new = _flatten_chunks(prompt.chunks)
            ends = [i for i, x in enumerate(new) if x == END]
            p, s = turns[-1][:2]
            prompt = _flat_ob_to_model_input(_flatten_chunks(p.chunks) + list(s) + new[ends[len(turns) - 1] + 1:])
        if expert:
            with LOCK:
                a = env.expert()
            if noise and k == nk:
                a = {**a, "dx": round(a["dx"] + rng.gauss(0, C["noise_cm"]), 1), "dy": round(a["dy"] + rng.gauss(0, C["noise_cm"]), 1)}
            noisy.append(noise and k == nk)
            toks, lps, text, thinking = expert_tokens(a), None, json.dumps(a), ""
        else:
            t0 = time.time()
            for attempt in range(8):
                try:
                    res = sampler.sample(prompt, 1, tinker.SamplingParams(max_tokens=C["max_tokens"], temperature=C["temperature"],
                                                                        stop=RENDERER.get_stop_sequences())).result()
                    break
                except Exception as exc:
                    print("sample error", seed, repr(exc)[:200], flush=True)
                    time.sleep(2 ** attempt)
            else:
                st["end"] = "api"
                break
            st["sample_s"] += time.time() - t0
            seq = res.sequences[0]
            toks, lps = list(seq.tokens), list(seq.logprobs)
            st["cache_hit"] += int(res.prompt_cache_hit_tokens or 0)
            msg, _ = RENDERER.parse_response(toks)
            content = msg["content"]
            text = content if isinstance(content, str) else "".join(c.get("text", "") for c in content if c.get("type") == "text")
            thinking = "" if isinstance(content, str) else "".join(c.get("thinking", "") for c in content if c.get("type") == "thinking")
            a = parse(text) or parse(thinking[-400:])
        st["gen_tokens"] += len(toks)
        st["prompt_tokens"] += prompt.length
        turns.append((prompt, toks) + ((lps,) if lps else ()))
        log.append({"k": k + 1, "state": o["state"], "thinking": thinking[-1500:], "text": text[-500:], "action": a})
        if a is None:
            st["parse_fail"] += 1
            a = {"dx": 0.0, "dy": 0.0, "dz": 0.0, "gripper": o["state"]["gripper"].replace("closed", "close")}
        log[-1]["obj"] = facts(env)
        with LOCK:
            o = env.step(a)
            log[-1]["held"] = bool(env.held())
            log[-1]["after"] = o["state"]
        st["actions"] += 1
        if o["success"]:
            st["success"] = True
            break
        msgs += [{"role": "assistant", "content": text}, obs_msg(o, k + 2)]
    st["final"] = o["state"]
    st["final_obj"] = facts(env)
    st["system"] = system
    st["noisy"] = noisy
    return st, turns, log


def facts(env):
    e = env.env
    name = {"Lift": "cube", "Stack": "cubeA"}.get(TASK, TASK[len("PickPlace"):])
    tz = env.table_z()
    cm = lambda v: [round(float(v[0]) * 100, 1), round(float(v[1]) * 100, 1), round(float(v[2] - tz) * 100, 1)]
    f = {"obj": cm(env.obs[name + "_pos"])}
    if PP:
        f["goal"] = cm(e.target_bin_placements[e.object_id])
    return f


def xyz(v):
    return f"x={v[0]} y={v[1]} z={v[2]}"


def feedback(st, lg, group):
    if C["feedback"] == "sib":
        ok = [(s, l) for s, _, l in group if s["success"]]
        if not ok:
            return None
        s, l = ok[0]
        moves = "\n".join(f"{t['k']}. {json.dumps(t['action'])} -> tool point {xyz([t['after'][c] for c in 'xyz'])}, gripper {t['after']['gripper']}"
                          for t in l)
        return ("Hindsight: a previous attempt from this exact starting scene succeeded with these actions "
                "(the tool point after each one is shown):\n" + moves + "\nUse this to act correctly.")
    f0 = lg[0]["obj"]
    lines = [f"Hindsight from the simulator about this episode: the object's center started at {xyz(f0['obj'])} cm (same frame as the tool point)."]
    if "goal" in f0:
        lines.append(f"The center of the target compartment is at x={f0['goal'][0]} y={f0['goal'][1]} cm.")
    for t in lg:
        a = t["action"] or {}
        if a.get("gripper") == "close" and t["state"]["gripper"] == "open":
            p, c = t["after"], t["obj"]["obj"]
            lines.append(f"Action {t['k']} closed the gripper with the tool point at {xyz([p[k] for k in 'xyz'])} while the object's center was at "
                         f"{xyz(c)}, an offset of dx={round(c[0] - p['x'], 1)} dy={round(c[1] - p['y'], 1)} cm; "
                         + ("it grasped the object." if t["held"] else "it grasped nothing."))
    fo = st["final_obj"]
    lines.append(f"At the end the object's center was at {xyz(fo['obj'])}" +
                 (f", {round(((fo['obj'][0] - fo['goal'][0]) ** 2 + (fo['obj'][1] - fo['goal'][1]) ** 2) ** 0.5, 1)} cm from the target in x-y." if "goal" in fo else ".")
                 + " The task was not completed. Use this to act correctly.")
    return " ".join(lines)


def teacher_input(st, turns, fb):
    msgs0 = [{"role": "system", "content": st["system"]}, {"role": "user", "content": "x"}]
    msgs1 = [{"role": "system", "content": st["system"] + "\n\n" + fb}, {"role": "user", "content": "x"}]
    a = _flatten_chunks(RENDERER.build_generation_prompt(msgs0, effort=C["effort"]).chunks)
    b = _flatten_chunks(RENDERER.build_generation_prompt(msgs1, effort=C["effort"]).chunks)
    c = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
    assert a[c:] == b[len(b) - len(a) + c:]
    full = _flatten_chunks(turns[-1][0].chunks) + list(turns[-1][1])
    assert full[:c] == a[:c]
    return b[:len(b) - len(a) + c], c, full


def sdpo_datum(teacher, st, turns, fb):
    pre, c, full = teacher_input(st, turns, fb)
    off = len(pre) - c
    tin = _flat_ob_to_model_input(pre + full[c:])
    fut = teacher.sample(prompt=tin, num_samples=1, sampling_params=tinker.SamplingParams(max_tokens=1),
                         include_prompt_logprobs=True, topk_prompt_logprobs=C["topk"])
    d = trajectory_to_data(Trajectory([Transition(ob=t[0], ac=TokensWithLogprobs(list(t[1]), list(t[2])), reward=0.0, episode_done=False)
                                       for t in turns], tinker.ModelInput.empty()), 0.0, include_provenance=False)
    assert len(d) == 1
    d = d[0]
    mask = d.loss_fn_inputs["mask"].tolist()
    slp = d.loss_fn_inputs["logprobs"].tolist()
    tgt = d.loss_fn_inputs["target_tokens"].tolist()
    topk = fut.result().topk_prompt_logprobs
    N, K = len(mask), C["topk"]
    T = [[0] * K for _ in range(N)]
    W = [[0.0] * K for _ in range(N)]
    n = ent = lpt = lps = 0.0
    for j in range(N):
        if not mask[j]:
            continue
        e = topk[j + 1 + off]
        if not e:
            continue
        m = max(lp for _, lp in e)
        z = sum(math.exp(lp - m) for _, lp in e)
        for i, (tok, lp) in enumerate(e[:K]):
            q = math.exp(lp - m) / z
            T[j][i], W[j][i] = tok, q
            ent -= q * (lp - m - math.log(z))
        lpt += next((lp for tok, lp in e if tok == tgt[j]), -20.0)
        lps += slp[j]
        n += 1
    datum = tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": tinker.TensorData.from_torch(torch.tensor(T, dtype=torch.long)),
                                                                    "weights": tinker.TensorData.from_torch(torch.tensor(W, dtype=torch.float32))})
    return datum, {"tokens": n, "teacher_entropy": ent, "teacher_lp": lpt, "student_lp": lps}


def probe(teacher, st, turns, lg, fb):
    k = next((i for i, t in enumerate(lg) if (t["action"] or {}).get("gripper") == "close" and t["state"]["gripper"] == "open"), None)
    if k is None:
        return None
    pre, c, _ = teacher_input(st, turns, fb)
    flat = _flatten_chunks(turns[k][0].chunks)
    res = teacher.sample(_flat_ob_to_model_input(pre + flat[c:]), 1, tinker.SamplingParams(max_tokens=C["max_tokens"], temperature=C["temperature"],
                                                                                         stop=RENDERER.get_stop_sequences())).result()
    msg, _ = RENDERER.parse_response(list(res.sequences[0].tokens))
    cont = msg["content"]
    a = parse(cont if isinstance(cont, str) else "".join(x.get("text", "") for x in cont if x.get("type") == "text"))
    p, o = lg[k]["state"], lg[k]["obj"]["obj"]
    err = lambda q: round(((p["x"] + q["dx"] - o[0]) ** 2 + (p["y"] + q["dy"] - o[1]) ** 2) ** 0.5, 2)
    return {"student_err": err(lg[k]["action"]), "teacher_err": err(a) if a else None, "teacher_action": a, "student_action": lg[k]["action"]}


def run(sampler, seed_list, tag, expert=False, write=True):
    res = list(POOL.map(lambda s: episode(sampler, s, expert), seed_list))
    if write:
        for st, _, lg in res:
            out(f"{tag}.jsonl", {**st, "log": lg})
    return res


def out(name, row, echo=False):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    if WB and name in ("sft.jsonl", "rl.jsonl", "summary.jsonl"):
        tag = row.get("eval", name.split(".")[0])
        m = {f"{tag}/{k}": v for k, v in row.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        if "eval" in row:
            m = {"eval/success_rate": row["success"] / row["n"], "eval/sft_step": SFT_STEP[0], **m}
        WB.log(m)
    if echo:
        print(json.dumps(row), flush=True)


def push():
    if C["push"]:
        os.system(f"cd {OUT} && git add *.json *.jsonl && git commit -qm progress && (git push -q origin HEAD:{C['push']} || "
                  f"(git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))")


def to_data(turns, adv, sft=False):
    tr = [Transition(ob=t[0], ac=TokensWithLogprobs(list(t[1]), list(t[2]) if len(t) > 2 else [0.0] * len(t[1])),
                     reward=0.0, episode_done=False) for t in turns]
    data = trajectory_to_data(Trajectory(tr, tinker.ModelInput.empty()), adv, include_provenance=False)
    if sft:
        return [tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": d.loss_fn_inputs["target_tokens"],
                                                                         "weights": d.loss_fn_inputs["mask"]}) for d in data]
    return [tinker.Datum(model_input=d.model_input, loss_fn_inputs={k: v for k, v in d.loss_fn_inputs.items() if k != "mask"})
            for d in data]


def mask_noisy(d, turns, noisy):
    w = d.loss_fn_inputs["weights"].tolist()
    for t, z in zip(turns, noisy):
        if z:
            a = t[0].length - 1
            assert all(x == 1.0 for x in w[a:a + len(t[1])])
            w[a:a + len(t[1])] = [0.0] * len(t[1])
    return tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": d.loss_fn_inputs["target_tokens"], "weights": w})


def billing(since):
    try:
        ev = tinker.AdminClient().get_billing_usage(since, since + dt.timedelta(hours=24)).result().data
        return round(sum(e.estimated_cost_usd or 0.0 for e in ev), 4)
    except Exception as exc:
        return f"{type(exc).__name__}"


def evaluate(sampler, tag):
    res = run(sampler, seeds(C["eval_seeds"]), tag)
    n = len(res)
    row = {"eval": tag, "success": sum(s["success"] for s, _, _ in res), "n": n,
           "gen_tokens_per_ep": round(sum(s["gen_tokens"] for s, _, _ in res) / n),
           "actions_per_ep": round(sum(s["actions"] for s, _, _ in res) / n, 2),
           "parse_fail": sum(s["parse_fail"] for s, _, _ in res),
           "prompt_tokens_per_ep": round(sum(s["prompt_tokens"] for s, _, _ in res) / n),
           "sample_s_per_action": round(sum(s["sample_s"] for s, _, _ in res) / max(1, sum(s["actions"] for s, _, _ in res)), 2)}
    out("summary.jsonl", row, echo=True)
    push()
    return row





def main():
    global T0, WB
    if os.environ.get("WANDB_API_KEY"):
        import wandb
        WB = wandb.init(project="agentic-robotics", group=TASK, name=OUT.name, config={**C, "task": TASK, "img": int(os.environ.get("LIFT_IMG", 256))})
    import faulthandler
    faulthandler.enable()
    T0 = time.time()
    since = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    out("config.json", C)
    push()
    service = tinker.ServiceClient()
    if not C["sft_steps"] and not C["rl_steps"]:
        if "/weights/" in C["load"]:
            sampler = service.create_training_client_from_state(C["load"]).result().save_weights_and_get_sampling_client().result()
        else:
            sampler = (service.create_sampling_client(model_path=C["load"]) if C["load"] else service.create_sampling_client(base_model=C["model"])).result()
        evaluate(sampler, "eval_base" if not C["load"] else "eval_loaded")
        out("summary.jsonl", {"billing_usd_today": billing(since)}, echo=True)
        service.close("success")
        return
    trainer = (service.create_training_client_from_state(C["load"]) if C["load"] else
               service.create_lora_training_client(base_model=C["model"], rank=C["rank"])).result()
    if C["sft_steps"]:
        out("summary.jsonl", {"trainer_ready_s": round(time.time() - T0)}, echo=True)
        push()
        demos = run(None, seeds(C["sft_seeds"]), "sft_demos", expert=True, write=False)
        data = [mask_noisy(d, turns, st["noisy"]) for st, turns, _ in demos if st["success"] for d in to_data(turns, 1.0, sft=True)]
        out("summary.jsonl", {"sft_demos": len(demos), "demo_success": sum(s["success"] for s, _, _ in demos), "datums": len(data),
                              "noisy_demos": sum(any(s["noisy"]) for s, _, _ in demos), "actions_per_demo": round(sum(s["actions"] for s, _, _ in demos) / len(demos), 2),
                              "tokens": sum(d.model_input.length for d in data)}, echo=True)
        for k in range(C["sft_steps"]):
            batch = random.Random(k).sample(data, min(C["sft_batch"], len(data)))
            fb = [trainer.forward_backward([d], loss_fn="cross_entropy") for d in batch]
            loss = sum(f.result().metrics.get("loss:sum", 0) for f in fb)
            trainer.optim_step(tinker.AdamParams(learning_rate=C["sft_lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            w = sum(sum(d.loss_fn_inputs["weights"].tolist()) for d in batch)
            SFT_STEP[0] = k + 1
            out("sft.jsonl", {"step": k, "loss_per_token": round(loss / max(w, 1), 4), "t": round(time.time() - T0)}, echo=True)
            push()
            if C["eval_every"] and (k + 1) % C["eval_every"] == 0 and k + 1 < C["sft_steps"]:
                evaluate(trainer.save_weights_and_get_sampling_client().result(), f"eval_sft{k + 1}")
        out("summary.jsonl", {"sft_ckpt": trainer.save_state(name="sft", ttl_seconds=14 * 86400).result().path,
                              "sft_sampler": trainer.save_weights_for_sampler(name="sft_s", ttl_seconds=14 * 86400).result().path}, echo=True)
    sampler = trainer.save_weights_and_get_sampling_client().result()
    evaluate(sampler, "eval_sft" if C["sft_steps"] else "eval_start")
    rl = seeds(C["rl_seeds"])
    teacher = sampler
    for step in range(C["rl_steps"]):
        t0 = time.time()
        ss = rl[(step * C["groups"]) % len(rl):][:C["groups"]]
        res = run(sampler, [s for s in ss for _ in range(C["group"])], f"rl{step}", write=False)
        data, rates, jobs = [], [], []
        for i in range(len(ss)):
            g = res[i * C["group"]:(i + 1) * C["group"]]
            r = [float(s["success"]) for s, _, _ in g]
            rates.append(sum(r) / len(r))
            if C["algo"] == "sdpo":
                for s, turns, lg in g:
                    fb = None if s["success"] else feedback(s, lg, g)
                    if fb is None:
                        continue
                    jobs.append((s, turns, lg, fb))
                continue
            if min(r) == max(r):
                continue
            for (s, turns, _), ri in zip(g, r):
                data += to_data(turns, ri - sum(r) / len(r))
        extra = {}
        if jobs:
            outs = list(POOL.map(lambda j: sdpo_datum(teacher, j[0], j[1], j[3]), jobs))
            data = [d for d, _ in outs]
            n = sum(m["tokens"] for _, m in outs)
            extra = {k: round(sum(m[k] for _, m in outs) / max(n, 1), 4) for k in ("teacher_entropy", "teacher_lp", "student_lp")}
            extra["distill_tokens"] = n
            pr = [x for x in POOL.map(lambda j: probe(teacher, j[0], j[1], j[2], j[3]), jobs[:C["probe"]]) if x and x["teacher_err"] is not None]
            if pr:
                extra |= {"probe_n": len(pr), "probe_student_err": round(sum(x["student_err"] for x in pr) / len(pr), 2),
                          "probe_teacher_err": round(sum(x["teacher_err"] for x in pr) / len(pr), 2),
                          "probe_teacher_better": sum(x["teacher_err"] < x["student_err"] for x in pr)}
                for x in pr:
                    out("probe.jsonl", {"step": step, **x})
            out("feedback.jsonl", {"step": step, "seed": jobs[0][0]["seed"], "feedback": jobs[0][3]})
        if data:
            fb = [trainer.forward_backward([d], loss_fn="cross_entropy" if C["algo"] == "sdpo" else "importance_sampling") for d in data]
            [f.result() for f in fb]
            trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            sampler = trainer.save_weights_and_get_sampling_client().result()
        out("rl.jsonl", {"step": step, "rates": rates, "mean": round(sum(rates) / len(rates), 3),
                         "mixed": sum(0 < x < 1 for x in rates), "datums": len(data),
                         "gen_tokens": sum(s["gen_tokens"] for s, _, _ in res), "s": round(time.time() - t0), **extra}, echo=True)
        push()
        if C["eval_every"] and (step + 1) % C["eval_every"] == 0 and step + 1 < C["rl_steps"]:
            evaluate(sampler, f"eval_rl{step + 1}")
    if C["rl_steps"]:
        out("summary.jsonl", {"rl_ckpt": trainer.save_state(name="rl", ttl_seconds=14 * 86400).result().path,
                              "rl_sampler": trainer.save_weights_for_sampler(name="rl_s", ttl_seconds=14 * 86400).result().path}, echo=True)
        evaluate(sampler, "eval_rl")
    out("summary.jsonl", {"billing_usd_today": billing(since)}, echo=True)
    push()
    service.close("success")
    if WB:
        WB.finish()


if __name__ == "__main__":
    main()
