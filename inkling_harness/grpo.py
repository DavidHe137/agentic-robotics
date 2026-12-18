import concurrent.futures as cf
import datetime as dt
import json
import os
import random
import re
import sys
import time
import types
from pathlib import Path

import tinker
from PIL import Image
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.completers import TokensWithLogprobs
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks, trajectory_to_data
from tinker_cookbook.rl.types import Trajectory, Transition

sys.path.insert(0, str(Path(__file__).parent))
import harness  # noqa: E402
import variants  # noqa: E402

C = json.loads((Path(__file__).parent / "grpo.json").read_text())
C = {k: type(v)(os.environ[k.upper()]) if k.upper() in os.environ and not isinstance(v, dict) else v for k, v in C.items()}
OUT = Path(sys.argv[1])
END = 200006  # tml_v0: closes a sampled model turn; the re-rendered history keeps one per past turn


class Tape:
    def __init__(self, sampler):
        self.sampler, self.turns = sampler, []

    def sample(self, prompt, n, params):
        if C.get("debug") and self.turns:
            p, s = self.turns[-1]
            a, b = _flatten_chunks(p.chunks) + list(s.tokens), _flatten_chunks(prompt.chunks)
            i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            dec = lambda xs: TOK.decode([x for x in xs if isinstance(x, int)])
            print("DEBUG", s.stop_reason, list(s.tokens[-4:]), len(a), i, repr(dec(a[i - 5:i + 15])), repr(dec(b[i - 5:i + 15])), flush=True)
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


class DemoSim(harness.Sim):
    def __init__(self, env_args, log_dir):
        from pear.envs.libero.demo_env import DemoLiberoEnv
        self.env_args = env_args
        self.history = []
        log_dir.mkdir(parents=True, exist_ok=True)
        config = {"env_class": "pear.envs.libero.demo_env.DemoLiberoEnv", "log_dir": str(log_dir)}
        [self.process], _ = DemoLiberoEnv.setup_env(harness.ServerContext(config, log_dir, [], print))
        self.process.start()
        if not self.process.wait_ready(harness.LiberoEnv.START_TIMEOUT_S):
            raise RuntimeError(f"simulator failed to start; see {self.process.log_path}")


DROID = {}


class DroidSim:
    def __init__(self, env_args, log_dir):
        self.row, self.history, self.i = DROID[env_args["droid"]], [], 0

    def call(self, action):
        r, i = self.row, self.i
        self.i += 1
        last = i == len(r["obs"]) - 1
        imgs = [Image.open(f"{r['droid']}/{i:02d}_{c}.jpg").convert("RGB").resize(s, Image.BICUBIC)
                for c, s in (("agentview", (1024, 576)), ("wrist", (512, 288)))]
        o = r["obs"][i]
        return {"instruction": r["instruction"], "images": imgs, "extras": {}, "executed": 1, "actions": [],
                "state": {"arm": {q: o[q] for q in ("x", "y", "z", "roll", "pitch", "yaw")}, "gripper": {"width": o["width"]}},
                "outcome": None if i == 0 else "reached", "done": last, "rewards": [float(last)]}

    def close(self):
        pass


harness.Sim = lambda env_args, log_dir: DroidSim(env_args, log_dir) if "droid" in env_args else DemoSim(env_args, log_dir)
TOOL_RE = re.compile(r"Tool point: x=(\S+) y=(\S+) z=(\S+) cm, yaw=(\S+) rad")


class Script:
    def __init__(self, targets):
        self.targets, self.queue = list(targets), []

    def sample(self, prompt, n, params):
        if not self.queue:
            pose, grip = self.targets.pop(0)
            tail = TOK.decode([x for x in _flatten_chunks(prompt.chunks)[-600:] if isinstance(x, int)])
            cur = dict(zip(("x", "y", "z", "yaw"), map(float, TOOL_RE.findall(tail)[-1])))
            arm = {q: round(pose[q] - cur[q], 1) for q in "xyz"}
            arm = {"x": arm["x"], "y": arm["y"], "z": arm["z"], "roll": 0.0, "pitch": 0.0,
                   "yaw": round((pose["yaw"] - cur["yaw"] + 3.141592653589793) % 6.283185307179586 - 3.141592653589793, 2)}
            self.queue = [{"arm": arm, "gripper": {"width": 0.0}}]
            if grip:
                self.queue.append({"arm": {q: 0.0 for q in arm}, "gripper": {"width": grip}})
        text = "```json\n" + json.dumps(self.queue.pop(0)) + "\n```"
        toks = [200001, 200008, 200010, 200001, 200004] + TOK.encode(text, add_special_tokens=False) + [200010, END]
        f = cf.Future()
        f.set_result(types.SimpleNamespace(prompt_cache_hit_tokens=0, sequences=[
            types.SimpleNamespace(tokens=toks, logprobs=[0.0] * len(toks), stop_reason="stop")]))
        return f


def episode(sampler, cfg, env, out):
    m = harness.Model.__new__(harness.Model)
    m.tinker, m.tok, m.renderer = tinker, TOK, RENDERER
    if "targets" in env:
        sampler, env = Script(env["targets"]), {k: v for k, v in env.items() if k != "targets"}
    m.client = Tape(sampler)
    try:
        s = harness.run_episode(cfg, env, out, model=m)
    except Exception as exc:
        s = {"env": env, "success": False, "end_reason": f"crash: {exc!r}"[:300]}
    return s, m.client.turns


def rollouts(sampler, cfg, envs, out, parallel=None):
    with cf.ThreadPoolExecutor(parallel or C["parallel"]) as ex:
        return list(ex.map(lambda ie: episode(sampler, cfg, ie[1], out / f"{ie[0]:03d}"), enumerate(envs)))


def to_data(turns, adv, keep_mask=False):
    tr = [Transition(ob=p, ac=TokensWithLogprobs(list(s.tokens), list(s.logprobs)), reward=0.0, episode_done=False)
          for p, s in turns]
    data = trajectory_to_data(Trajectory(tr, tinker.ModelInput.empty()), adv, include_provenance=False)
    if keep_mask:
        return data
    return [tinker.Datum(model_input=d.model_input, loss_fn_inputs={k: v for k, v in d.loss_fn_inputs.items() if k != "mask"})
            for d in data]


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
    if C.get("push"):
        os.system(f"cd {OUT} && git add *.json *.jsonl && git commit -qm 'grpo progress' && (git push -q origin HEAD:{C['push']} || (git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}))")


def main():
    if C.get("budget_mult", 1) != 1:
        f = Path(os.environ["PEAR_ROOT"]) / "pear/envs/libero/env.py"
        old = '{"libero_spatial": 220, "libero_object": 280, "libero_goal": 300, "libero_10": 520}'
        f.write_text(f.read_text().replace(old, "{k: v * %d for k, v in %s.items()}" % (C["budget_mult"], old)))
    since = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    cfg = {**variants.get(C["variant"]), "save_frames": False, **C["overrides"]}
    tasks = [dict(zip(("suite", "task_id", "trial_id"), (t.split(":")[0], *map(int, t.split(":")[1:])))) for t in C["tasks"].split(",")]
    service = tinker.ServiceClient()
    log("config.json", {**C, "cfg": cfg, "model": harness.MODEL})
    for attempt in range(5):
        try:
            trainer = service.create_lora_training_client(base_model=harness.MODEL, rank=C["rank"]).result(timeout=300)
            sampler = base = trainer.save_weights_and_get_sampling_client().result(timeout=600)
            break
        except Exception as exc:
            log("steps.jsonl", {"setup_retry": attempt, "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    log("steps.jsonl", {"trainer": "ready", "time": time.strftime("%H:%M:%S", time.gmtime())})
    if C.get("sft_droid"):
        rows = [json.loads(line) for line in open(C["sft_droid"])][:C["sft_n"]]
        DROID.update((r["droid"], r) for r in rows)
        dcfg = {**cfg, "droid_frames": True}
        for k in range(C["sft_steps"]):
            batch = [rows[(k * C["sft_batch"] + j) % len(rows)] for j in range(C["sft_batch"])]
            res = rollouts(None, dcfg, [{"droid": r["droid"], "targets": r["targets"]} for r in batch], OUT / "sft_droid" / f"{k:04d}", C.get("sft_parallel"))
            data = [tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": d.loss_fn_inputs["target_tokens"], "weights": d.loss_fn_inputs["mask"]})
                    for s, turns in res if s["success"] for d in to_data(turns, 1.0, keep_mask=True)]
            fb = [trainer.forward_backward([d], loss_fn="cross_entropy") for d in data]
            m = [f.result().metrics for f in fb]
            trainer.optim_step(tinker.AdamParams(learning_rate=C["sft_lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            w = sum(sum(d.loss_fn_inputs["weights"].tolist()) for d in data)
            log("sft.jsonl", {"step": k, "episodes": len(rows), "datums": len(data), "tokens": sum(d.model_input.length for d in data),
                              "trained_tokens": w, "loss_per_token": sum(x.get("loss:sum", 0) for x in m) / max(w, 1),
                              "fails": [s["end_reason"] for s, _ in res if not s["success"]][:3]})
        sampler = base = trainer.save_weights_and_get_sampling_client().result()
    if C.get("sft_n", 0) and not C.get("sft_droid"):
        demos = [json.loads(line) for line in open(C["sft_demos"])]
        order = list(dict.fromkeys((d["suite"], d["task_id"]) for d in demos))[:C.get("sft_tasks", 1)]
        demos = [d for t in order for d in [d for d in demos if d["success"] and (d["suite"], d["task_id"]) == t][:C["sft_n"]]]
        envs = [{"suite": d["suite"], "task_id": d["task_id"], "trial_id": 0, "init": d["init"], "targets": d["targets"]} for d in demos]
        res = rollouts(None, cfg, envs, OUT / "sft_demos", C.get("sft_parallel"))
        data = []
        for s, turns in res:
            log("sft_demos.jsonl", {k: v for k, v in s.items() if k != "variant"})
            if s["success"]:
                data += [tinker.Datum(model_input=d.model_input, loss_fn_inputs={"target_tokens": d.loss_fn_inputs["target_tokens"], "weights": d.loss_fn_inputs["mask"]})
                         for d in to_data(turns, 1.0, keep_mask=True)]
        for k in range(C["sft_steps"]):
            fb = [trainer.forward_backward([d], loss_fn="cross_entropy") for d in random.Random(k).sample(data, min(C.get("sft_batch", 16), len(data)))]
            m = [f.result().metrics for f in fb]
            trainer.optim_step(tinker.AdamParams(learning_rate=C["sft_lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            log("sft.jsonl", {"step": k, "tasks": len(order), "demos_used": sum(s["success"] for s, _ in res), "datums": len(data),
                              "tokens": sum(d.model_input.length for d in data), "loss": [x.get("loss:sum") for x in m]})
        sampler = base = trainer.save_weights_and_get_sampling_client().result()
    for step in range(C["steps"]):
        t0 = time.time()
        envs = [t for t in tasks for _ in range(C["group"])]
        res = rollouts(sampler, cfg, envs, OUT / f"step{step}")
        t1 = time.time()
        data, groups = [], []
        for i, t in enumerate(tasks):
            g = res[i * C["group"]:(i + 1) * C["group"]]
            r = [float(s["success"]) for s, _ in g]
            groups.append(sum(r))
            b = sum(r) / len(r) if C["baseline"] < 0 else C["baseline"]
            if C["baseline"] < 0 and min(r) == max(r):
                continue
            for (s, turns), ri in zip(g, r):
                data += to_data(turns, ri - b) if turns else []
        train_tok = sum(d.model_input.length for d in data)
        fb = [trainer.forward_backward([d], loss_fn="importance_sampling") for d in data]
        metrics = [f.result().metrics for f in fb]
        if data:
            trainer.optim_step(tinker.AdamParams(learning_rate=C["lr"], beta1=0.9, beta2=0.95, eps=1e-8)).result()
            sampler = trainer.save_weights_and_get_sampling_client().result()
        for s, _ in res:
            log("episodes.jsonl", {"step": step, **{k: v for k, v in s.items() if k != "variant"}})
        log("steps.jsonl", {
            "step": step, "success": [g / C["group"] for g in groups], "mean_success": sum(groups) / len(res),
            "mixed_groups": sum(0 < g < C["group"] for g in groups), "datums": len(data), "train_tokens": train_tok,
            "gen_tokens": sum(s.get("gen_tokens", 0) for s, _ in res), "prompt_tokens": sum(s.get("prompt_tokens", 0) for s, _ in res),
            "max_seq": max([d.model_input.length for d in data] or [0]), "context_ends": sum(s.get("end_reason") == "context" for s, _ in res),
            "rollout_s": round(t1 - t0), "train_s": round(time.time() - t1),
            "loss": [m.get("loss:sum") for m in metrics][:4], "billing": billing(since)})
        b = billing(since)
        if any(isinstance(v, list) and v[1] > 0 and "storage" not in k for k, v in b.items()):
            log("steps.jsonl", {"abort": "non-zero Tinker cost", "billing": b})
            return
    if C["steps"]:
        log("steps.jsonl", {"checkpoint": trainer.save_weights_for_sampler(name="final", ttl_seconds=7 * 86400).result().path})
    if C["eval"]:
        for name, smp in [m for m in (("base", base), ("trained", sampler)) if m[0] in C["eval_models"]]:
            envs = [dict(zip(("suite", "task_id", "trial_id"), (t.split(":")[0], *map(int, t.split(":")[1:])))) for t in C["eval"].split(",")]
            envs = [{**e, "trial_id": e["trial_id"] + k} for e in envs for k in range(C["eval_trials"])]
            res = rollouts(smp, cfg, envs, OUT / f"eval_{name}")
            for s, _ in res:
                log("eval.jsonl", {"model": name, **{k: v for k, v in s.items() if k != "variant"}})
            log("steps.jsonl", {"eval": name, "success": sum(s["success"] for s, _ in res), "n": len(res),
                                "gen_tokens": sum(s.get("gen_tokens", 0) for s, _ in res)})
    log("steps.jsonl", {"done": True, "billing": billing(since)})
    service.close("success")


TOK = tokenizer_utils.get_tokenizer(harness.TOKENIZER_MODEL)
RENDERER = renderers.get_renderer("tml_v0", TOK)
if __name__ == "__main__":
    main()
