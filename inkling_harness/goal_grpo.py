import concurrent.futures as cf
import datetime as dt
import json
import os
import random
import sys
import time
from pathlib import Path

import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.completers import TokensWithLogprobs
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks, trajectory_to_data
from tinker_cookbook.rl.types import Trajectory, Transition

sys.path.insert(0, str(Path(__file__).parent))
import goal_reach as G  # noqa: E402
import harness  # noqa: E402

C = json.loads((Path(__file__).parent / "goal_grpo.json").read_text())
C.update(json.loads(os.environ.get("ARM") or "{}"))
OUT = Path(sys.argv[1])
END = 200006
TRAIN_SCENES = G.SCENES
EVAL_SCENES = [(s, t) for t in range(5, 10) for s in ("libero_spatial", "libero_object", "libero_goal", "libero_10")]


class Tape:
    def __init__(self, sampler):
        self.sampler, self.turns = sampler, []

    def sample(self, prompt, n, params):
        if self.turns and self.turns[-1][1].tokens[-1] == END:
            new = _flatten_chunks(prompt.chunks)
            ends = [i for i, x in enumerate(new) if x == END]
            if len(ends) >= len(self.turns):
                p, s = self.turns[-1]
                prompt = _flat_ob_to_model_input(_flatten_chunks(p.chunks) + list(s.tokens) + new[ends[len(self.turns) - 1] + 1:])
        res = self.sampler.sample(prompt, n, params).result()
        self.turns.append((prompt, res.sequences[0]))
        f = cf.Future()
        f.set_result(res)
        return f


def goals(scenes, n, seed):
    rng = random.Random(seed)
    return [{"suite": s, "task_id": t, "trial_id": 0, "dist": rng.choice([10, 15]), "dz_sign": 1 - 2 * (i % 2),
             "seed": rng.randrange(10 ** 9)} for i, (s, t) in enumerate(rng.sample(scenes, n))]


def episode(sampler, ep, out):
    m = harness.Model.__new__(harness.Model)
    m.tinker, m.tok, m.renderer, m.client = tinker, TOK, RENDERER, Tape(sampler)
    try:
        s = G.run_episode(ep, out, m)
    except Exception as exc:
        s = {**ep, "success": False, "end": f"crash: {exc!r}"[:300]}
    return s, m.client.turns


def rollouts(sampler, eps, out):
    with cf.ThreadPoolExecutor(C["parallel"]) as ex:
        return list(ex.map(lambda ie: episode(sampler, ie[1], out / f"{ie[0]:03d}"), enumerate(eps)))


def reward(s):
    return 1 - s["d_final"] / s["d_start"] if "d_final" in s else None


def to_data(turns, adv):
    tr = [Transition(ob=p, ac=TokensWithLogprobs(list(s.tokens), list(s.logprobs)), reward=0.0, episode_done=False)
          for p, s in turns]
    data = trajectory_to_data(Trajectory(tr, tinker.ModelInput.empty()), adv, include_provenance=False)
    if C.get("answer_only"):
        keep = [x for _, s in turns for x in answer_mask(list(s.tokens))]
        for d in data:
            a = d.loss_fn_inputs["advantages"].to_numpy()
            idx = [i for i, m in enumerate(d.loss_fn_inputs["mask"].to_numpy()) if m > 0]
            a[idx] = a[idx] * keep[:len(idx)]
            keep = keep[len(idx):]
            d.loss_fn_inputs["advantages"] = tinker.TensorData.from_numpy(a)
    return [tinker.Datum(model_input=d.model_input, loss_fn_inputs={k: v for k, v in d.loss_fn_inputs.items() if k != "mask"})
            for d in data]


def answer_mask(tokens):
    k = max([i for i, t in enumerate(tokens) if t == 200004], default=-1)
    return [float(i > k) for i in range(len(tokens))]


def billing(since):
    try:
        ev = tinker.AdminClient().get_billing_usage(since, since + dt.timedelta(hours=24)).result().data
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    out = {}
    for e in ev:
        k = f"{e.base_model}/{e.event_info.type}"
        q = getattr(e.event_info, "token_count", None) or getattr(e.event_info, "gigabyte_hours", None) or getattr(e.event_info, "count", 0)
        out.setdefault(k, [0, 0.0])
        out[k][0] += q
        out[k][1] += e.estimated_cost_usd or 0.0
    return out


def log(name, row):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)
    if C.get("push") and name != "episodes.jsonl" and name != "eval.jsonl":
        os.system(f"cd {OUT} && git add *.json *.jsonl && git commit -qm 'goal grpo progress' && "
                  f"(git push -q origin HEAD:{C['push']} || (git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))")


def evaluate(name, smp, eps, step=None):
    res = rollouts(smp, eps, OUT / f"eval_{name}")
    for s, _ in res:
        log("eval.jsonl", {"model": name, **s})
    ok = [s for s, _ in res if "d_final" in s]
    log("steps.jsonl", {"eval": name, "at_step": step, "n": len(ok), "success": sum(s["success"] for s in ok),
                        "mean_reward": sum(map(reward, ok)) / max(1, len(ok)),
                        "mean_d_final": sum(s["d_final"] for s in ok) / max(1, len(ok)),
                        "gen_tokens": sum(s.get("gen_tokens", 0) for s in ok)})


def main():
    since = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    service = tinker.ServiceClient()
    t_start, first = time.time(), 0
    prev = [json.loads(l) for l in open(OUT / "steps.jsonl")] if C.get("resume") and (OUT / "steps.jsonl").exists() else []
    states = [r for r in prev if "state" in r]
    if any("done" in r for r in prev):
        return
    if states:
        first = states[-1]["next_step"]
        make = getattr(service, "create_training_client_from_state_with_optimizer", None) or service.create_training_client_from_state
        trainer = make(states[-1]["state"])
        trainer = trainer.result() if hasattr(trainer, "result") else trainer
        log("steps.jsonl", {"resumed": states[-1]["state"], "from_step": first})
    else:
        trainer = service.create_lora_training_client(base_model=harness.MODEL, rank=C["rank"]).result()
    sampler = base = trainer.save_weights_and_get_sampling_client().result()
    log("config.json", {**C, "model": harness.MODEL, "cfg": G.CFG})
    eval_eps = [{**g, "sample": j} for g in goals(EVAL_SCENES, C["eval_goals"], 12345) for j in range(C["eval_samples"])]
    if C.get("fixed"):
        eval_eps = [{**g, "sample": j} for g in goals(TRAIN_SCENES, C["goals"], 1000 * C.get("seed", 0)) for j in range(C["group"])]
    if "base" in C["eval_models"] and not first:
        evaluate("base", base, eval_eps, 0)
    for step in range(first, C["steps"]):
        if time.time() - t_start > C.get("budget_s", 10 ** 9):
            log("steps.jsonl", {"state": trainer.save_state(name=f"step{step}").result().path, "next_step": step})
            service.close("success")
            return
        if C.get("eval_every") and step and step % C["eval_every"] == 0 and step not in [r.get("at_step") for r in prev]:
            evaluate(f"step{step}", sampler, eval_eps, step)
        t0 = time.time()
        gs = goals(TRAIN_SCENES, C["goals"], 1000 * C.get("seed", 0) + (0 if C.get("fixed") else step))
        eps = [{**g, "sample": j} for g in gs for j in range(C["group"])]
        res = rollouts(sampler, eps, OUT / f"step{step}")
        t1 = time.time()
        data, spread, means, mixed = [], [], [], 0
        for i in range(len(gs)):
            grp = [(s, t) for s, t in res[i * C["group"]:(i + 1) * C["group"]] if reward(s) is not None and t]
            r = [reward(s) for s, _ in grp]
            if len(r) < 2:
                continue
            b = sum(r) / len(r)
            means.append(b)
            spread.append(max(r) - min(r))
            mixed += 0 < sum(s["success"] for s, _ in grp) < len(grp)
            if spread[-1] < 0.01:
                continue
            for (s, turns), ri in zip(grp, r):
                data += to_data(turns, ri - b)
        fb = [trainer.forward_backward([d], loss_fn="importance_sampling") for d in data]
        [f.result() for f in fb]
        if data:
            trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            sampler = trainer.save_weights_and_get_sampling_client().result()
        for s, _ in res:
            log("episodes.jsonl", {"step": step, **s})
        ok = [s for s, _ in res if "d_final" in s]
        b = billing(since)
        log("steps.jsonl", {"step": step, "mean_reward": sum(means) / max(1, len(means)), "group_means": means,
                            "group_spread": spread, "mixed_groups": mixed, "groups": len(means), "success": sum(s["success"] for s in ok), "n": len(ok),
                            "mean_d_final": sum(s["d_final"] for s in ok) / max(1, len(ok)), "datums": len(data),
                            "train_tokens": sum(d.model_input.length for d in data),
                            "gen_tokens": sum(s.get("gen_tokens", 0) for s in ok), "rollout_s": round(t1 - t0),
                            "train_s": round(time.time() - t1), "billing": b})
        if any(isinstance(v, list) and v[1] > 0 and "storage" not in k for k, v in b.items()):
            log("steps.jsonl", {"abort": "non-zero Tinker cost", "billing": b})
            return
    if C["steps"]:
        log("steps.jsonl", {"checkpoint": trainer.save_weights_for_sampler(name="final", ttl_seconds=7 * 86400).result().path})
        if "trained" in C["eval_models"]:
            evaluate("trained", sampler, eval_eps, C["steps"])
    log("steps.jsonl", {"done": True, "billing": billing(since)})
    service.close("success")


TOK = tokenizer_utils.get_tokenizer(harness.TOKENIZER_MODEL)
RENDERER = renderers.get_renderer("tml_v0", TOK)
if __name__ == "__main__":
    main()
