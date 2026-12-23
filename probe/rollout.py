import concurrent.futures as cf
import datetime as dt
import json
import os
import random
import re
import sys
import threading
import time
from pathlib import Path

import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.completers import TokensWithLogprobs
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks, trajectory_to_data
from tinker_cookbook.rl.types import Trajectory, Transition

from env import INSTRUCTIONS, TASK, YAW, Lift

C = {
    "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free",
    "effort": 0.5, "temperature": 1.0, "max_tokens": 8192, "max_actions": 8, "parallel": 16,
    "eval_seeds": "0:50", "sft_seeds": "1000:1100", "sft_steps": 0, "sft_batch": 32, "sft_lr": 2e-4,
    "rl_seeds": "2000:2100", "rl_steps": 0, "group": 8, "groups": 4, "lr": 4e-5, "rank": 32,
    "load": "", "eval_every": 0, "push": "", "demo_parallel": 1, "noise_frac": 0.0, "noise_cm": 4.0, "noise_turns": 1, "watch": 4, "watch_fails": 4, "camera": 0, "compute": 0, "oracle": 0, "height": 0,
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
        f". Gripper {s['gripper']}, width {s['width']} cm." + ("".join(" The {} is at x={} y={} z={} cm.".format(k if k.endswith("floor") else "center of the " + k, *p) for k, p in o["objects"].items()) if C["oracle"] else "")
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
        o["camera"] = env.camera()
    system = SYSTEM % (INSTRUCTIONS[TASK], C["max_actions"])
    facts = [o["camera"]] if C["camera"] else []
    if C["height"]:
        where = [(k, p[2]) for k, p in o["objects"].items()]
        facts.append(" ".join(f"The {k} is at z={z} cm." if k.endswith("floor") else f"The center of the {k} is at z={z} cm while it rests there." for k, z in where) +
                     f" To grasp the {where[0][0]}, the tool point must be at the height of its center when the gripper closes.")
    if C["compute"]:
        facts.append("Before each move, compute the x and y of the place you are moving to from where it appears in the front image" + (" and the camera pose above." if C["camera"] else "."))
    if facts:
        system = system.replace("\nReply with", "\n" + "\n".join(facts) + "\nReply with")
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
            for attempt in range(5):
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
        log.append({"k": k + 1, "state": o["state"], "objects": o["objects"], "tokens": len(toks), "thinking": thinking[-1500:], "text": text[-500:], "action": a})
        if WB and not expert:
            log[-1]["img"] = o["images"][0].resize((160, 160))
        if a is None:
            st["parse_fail"] += 1
            a = {"dx": 0.0, "dy": 0.0, "dz": 0.0, "gripper": o["state"]["gripper"].replace("closed", "close")}
        with LOCK:
            o = env.step(a)
        st["actions"] += 1
        if WB and not expert:
            st["last_img"] = o["images"][0].resize((160, 160))
        if o["success"]:
            st["success"] = True
            break
        msgs += [{"role": "assistant", "content": text}, obs_msg(o, k + 2)]
    st["final"] = o["state"]
    st["noisy"] = noisy
    return st, turns, log


def run(sampler, seed_list, tag, expert=False, write=True):
    res = list(POOL.map(lambda s: episode(sampler, s, expert), seed_list))
    if write:
        for st, _, lg in res:
            out(f"{tag}.jsonl", {**{k: v for k, v in st.items() if k != "last_img"}, "log": [{k: v for k, v in x.items() if k != "img"} for x in lg]})
    return res


def out(name, row, echo=False):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    if WB and name in ("sft.jsonl", "rl.jsonl", "summary.jsonl"):
        tag = row.get("eval", name.split(".")[0])
        m = {f"{tag}/{k}": v for k, v in row.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        if "eval" in row:
            m = {"eval/success_rate": row["success"] / row["n"], **{f"eval/{k}": v for k, v in row.items() if k in ("gen_tokens_per_ep", "actions_per_ep", "parse_fail")}}
        WB.log({**m, "train_step": SFT_STEP[0]})
    if echo:
        print(json.dumps(row), flush=True)


def push():
    if C["push"]:
        os.system(f"cd {OUT.parent.parent} && git add {OUT.parent.name}/{OUT.name} && git commit -qm progress && (git push -q origin HEAD:{C['push']} || "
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
    if WB:
        rollouts(res, tag)
    push()
    return row


def rollouts(res, tag):
    import wandb
    from PIL import Image
    fails = [r for r in res[C["watch"]:] if not r[0]["success"]][:C["watch_fails"]]
    table = wandb.Table(columns=["train_step", "eval", "seed", "success", "actions", "gen_tokens", "frames", "transcript"])
    media = {}
    for i, (st, _, lg) in enumerate(res[:C["watch"]] + fails):
        frames = [x["img"] for x in lg] + [st[k] for k in ("last_img",) if k in st]
        if not frames:
            continue
        cols = min(len(frames), 9)
        strip = Image.new("RGB", (160 * cols, 160 * ((len(frames) + cols - 1) // cols)))
        for j, f in enumerate(frames):
            strip.paste(f, (160 * (j % cols), 160 * (j // cols)))
        cap = f"seed {st['seed']} {'success' if st['success'] else 'fail'} in {st['actions']} actions: " + " | ".join(
            json.dumps(x["action"]) for x in lg)
        transcript = "\n\n".join(f"[{x['k']}] {x['state']}\n{x['thinking'][-600:]}\n{x['text'][-200:]}\n-> {json.dumps(x['action'])}" for x in lg)
        table.add_data(SFT_STEP[0], tag, st["seed"], st["success"], st["actions"], st["gen_tokens"], wandb.Image(strip), transcript)
        if i < C["watch"]:
            media[f"watch/seed{st['seed']}"] = wandb.Image(strip, caption=cap)
    WB.log({**media, f"rollouts/{tag}": table, "train_step": SFT_STEP[0]})





def main():
    global T0, WB
    if os.environ.get("WANDB_API_KEY"):
        import wandb
        WB = wandb.init(project="agentic-robotics", group=TASK, name=OUT.name, config={**C, "task": TASK, "img": int(os.environ.get("LIFT_IMG", 256))})
        WB.define_metric("train_step")
        WB.define_metric("*", step_metric="train_step")
        out("summary.jsonl", {"wandb_url": WB.url}, echo=True)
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
    for step in range(C["rl_steps"]):
        t0 = time.time()
        ss = rl[(step * C["groups"]) % len(rl):][:C["groups"]]
        res = run(sampler, [s for s in ss for _ in range(C["group"])], f"rl{step}", write=False)
        data, rates = [], []
        for i in range(len(ss)):
            g = res[i * C["group"]:(i + 1) * C["group"]]
            r = [float(s["success"]) for s, _, _ in g]
            rates.append(sum(r) / len(r))
            if min(r) == max(r):
                continue
            for (s, turns, _), ri in zip(g, r):
                data += to_data(turns, ri - sum(r) / len(r))
        if data:
            fb = [trainer.forward_backward([d], loss_fn="importance_sampling") for d in data]
            [f.result() for f in fb]
            trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            sampler = trainer.save_weights_and_get_sampling_client().result()
        SFT_STEP[0] = C["sft_steps"] + step + 1
        out("rl.jsonl", {"step": step, "rates": rates, "mean": round(sum(rates) / len(rates), 3),
                         "mixed": sum(0 < x < 1 for x in rates), "datums": len(data),
                         "gen_tokens": sum(s["gen_tokens"] for s, _, _ in res), "s": round(time.time() - t0)}, echo=True)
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
