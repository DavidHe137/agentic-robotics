"""Generalization exam: python exam.py <out dir> model=<tinker sampler path or empty for base> [conds=...] [eval_seeds=200:400]
Same prompt, images and actions as lift/run.py. Two additions: the instruction names the object, and a malformed action gets a one-line error."""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

A = dict(a.split("=", 1) for a in sys.argv[2:])
OUT = Path(sys.argv[1])
from scenes import CONDS, NAMES, Exam  # also puts lift/ on the path
sys.argv = sys.argv[:2]
import run as lift
import tinker

SEEDS = lift.seeds(A.get("eval_seeds", "200:400"))
CS = A.get("conds", ",".join(CONDS)).split(",")
MAX_ACTIONS = 8
PARSE_ERROR = "Your last reply had no valid JSON action, so the arm did not move. "
BAD = {(r["cond"], r["seed"]) for r in map(json.loads, open(Path(__file__).parent / "unsolvable.jsonl"))}
LOCK, FLOCK, TL = threading.Lock(), threading.Lock(), threading.local()


def sample(sampler, prompt):
    for attempt in range(8):
        try:
            return list(sampler.sample(prompt, 1, tinker.SamplingParams(max_tokens=int(A.get("max_tokens", 8192)), temperature=1.0, stop=lift.RENDERER.get_stop_sequences())).result(timeout=900).sequences[0].tokens)
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError("sampling failed 8 times")


def episode(sampler, cond, seed):
    with LOCK:
        if not hasattr(TL, "env"):
            TL.env = Exam()
        env = TL.env
        o = env.reset(cond, seed)
        start = {n: [round(float(v) * 100, 1) for v in env.pos(n)[:2]] for n in env.present}
    system = lift.SYSTEM % (f"pick up the {NAMES[env.target]} and lift it", MAX_ACTIONS)
    if A.get("facts"):
        with LOCK:
            system = system.replace("\nReply with", "\n" + env.facts(int(A.get("approach", 0))) + "\nReply with")
    msgs, turns, log = [{"role": "system", "content": system}, lift.obs_msg(o, 1)], [], []
    st = {"cond": cond, "seed": seed, "target": env.target, "start": start, "success": False, "went_to": None, "lifted_other": False, "parse_fail": 0, "gen_tokens": 0}
    for k in range(MAX_ACTIONS):
        prompt = lift.RENDERER.build_generation_prompt(msgs, effort=0.5)
        if turns and turns[-1][1][-1] == lift.END:
            new = lift._flatten_chunks(prompt.chunks)
            ends = [i for i, x in enumerate(new) if x == lift.END]
            p, s = turns[-1]
            prompt = lift._flat_ob_to_model_input(lift._flatten_chunks(p.chunks) + s + new[ends[len(turns) - 1] + 1:])
        toks = sample(sampler, prompt)
        content = lift.RENDERER.parse_response(toks)[0]["content"]
        text = content if isinstance(content, str) else "".join(c.get("text", "") for c in content if c.get("type") == "text")
        thinking = "" if isinstance(content, str) else "".join(c.get("thinking", "") for c in content if c.get("type") == "thinking")
        a = lift.parse(text) or lift.parse(thinking[-400:])
        turns.append((prompt, toks))
        st["gen_tokens"] += len(toks)
        log.append({"state": o["state"], "thinking": thinking[-600:], "text": text[-300:], "action": a})
        with LOCK:
            o = env.step(a) if a else env.observe()
            if a and a["gripper"] == "close" and st["went_to"] is None:
                st["went_to"] = env.nearest()
            st["lifted_other"] |= any(env.lifted(n) for n in env.present if n != env.target)
        st["parse_fail"] += a is None
        if o["success"]:
            st["success"] = True
            break
        m = lift.obs_msg(o, k + 2)
        if a is None:
            m["content"][-1]["text"] = PARSE_ERROR + m["content"][-1]["text"]
        msgs += [{"role": "assistant", "content": text}, m]
    st["actions"] = len(log)
    with FLOCK, open(OUT / "episodes.jsonl", "a") as f:
        f.write(json.dumps({**st, "log": log}) + "\n")
    return st


def summary(cond, rows):
    n = len(rows)
    r = {"cond": cond, "n": n, "success": sum(s["success"] for s in rows),
         "went_to_named": sum(s["went_to"] == s["target"] for s in rows), "went_to_other": sum(s["went_to"] not in (s["target"], "neither", None) for s in rows),
         "neither": sum(s["went_to"] == "neither" for s in rows), "never_closed": sum(s["went_to"] is None for s in rows), "lifted_other": sum(s["lifted_other"] for s in rows),
         "by_target": {t: [sum(s["success"] for s in rows if s["target"] == t), c] for t, c in Counter(s["target"] for s in rows).items()},
         "went_by_target": {t: dict(Counter(str(s["went_to"]) for s in rows if s["target"] == t)) for t in {s["target"] for s in rows}},
         "parse_fail": sum(s["parse_fail"] for s in rows), "gen_tokens_per_ep": round(sum(s["gen_tokens"] for s in rows) / n), "actions_per_ep": round(sum(s["actions"] for s in rows) / n, 2)}
    with open(OUT / "summary.jsonl", "a") as f:
        f.write(json.dumps(r) + "\n")
    print(json.dumps(r), flush=True)


def push():
    if A.get("push"):
        d, b = OUT.parent.parent, A["push"]
        subprocess.run(f"git add -A . && git commit -qm exam; for i in 1 2 3 4 5; do git pull -q --rebase origin {b} && git push -q origin HEAD:{b} && break; sleep $((RANDOM % 10)); done", shell=True, cwd=d)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "config.json").write_text(json.dumps({**A, "conds": CS, "seeds": [SEEDS[0], SEEDS[-1]]}))
    service = tinker.ServiceClient()
    path = A.get("model", "")
    sampler = (service.create_sampling_client(model_path=path) if path else service.create_sampling_client(base_model=lift.C["model"])).result()
    with cf.ThreadPoolExecutor(int(A.get("parallel", 12))) as pool:
        for c in CS:
            summary(c, list(pool.map(lambda s: episode(sampler, c, s), [s for s in SEEDS if (c, s) not in BAD])))
            push()
    service.close("success")
