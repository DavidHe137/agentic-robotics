import concurrent.futures as cf
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as V


def jobs(variants, episodes, trials, overrides, samples=1):
    out = []
    for vname in variants.split(","):
        cfg = V.get(vname.strip())
        cfg.update(json.loads(overrides or "{}"))
        for item in episodes.split(","):
            suite, task, trial = item.strip().split(":")
            for k in range(trials):
                for j in range(samples):
                    out.append((cfg, {"suite": suite, "task_id": int(task), "trial_id": int(trial) + k, "sample": j}))
    return out


def plan(variants, episodes, trials, overrides, per_job, samples, max_parallel):
    n = max(1, -(-len(jobs(variants, episodes, trials, overrides, samples)) // per_job))
    print(f"chunks={json.dumps(list(range(n)))}")
    print(f"max_parallel={max_parallel}")


def run(variants, episodes, trials, overrides, per_job, samples, max_parallel, index, out):
    import harness

    all_jobs = jobs(variants, episodes, trials, overrides, samples)
    n = max(1, -(-len(all_jobs) // per_job))
    mine = all_jobs[index::n]
    fake = all(cfg.get("fake") for cfg, _ in mine)
    model = harness.FakeModel() if fake else harness.Model()
    out = Path(out)

    def one(job):
        cfg, env_args = job
        env_args = dict(env_args)
        sample = env_args.pop("sample")
        name = f"{env_args['suite']}_t{env_args['task_id']}_r{env_args['trial_id']}_s{sample}"
        try:
            res = harness.run_episode(cfg, env_args, out / cfg["name"] / name, fake=cfg.get("fake", False),
                                      model=None if cfg.get("fake") else model)
            return {**res, "sample": sample}
        except Exception as exc:
            return {"variant": cfg["name"], "env": env_args, "sample": sample, "success": False,
                    "end_reason": f"crash: {exc!r}"[:300]}

    with cf.ThreadPoolExecutor(len(mine)) as ex:
        res = list(ex.map(one, mine))
    if hasattr(model, "close"):
        model.close()
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "results.jsonl", "w") as f:
        for s in res:
            f.write(json.dumps(s) + "\n")


if __name__ == "__main__":
    conf = json.loads((Path(__file__).parent / "sweep.json").read_text())
    a = {k: os.environ.get(k.upper()) or conf[k] for k in conf}
    for k in ("trials", "samples", "per_job", "max_parallel"):
        a[k] = int(a[k])
    if isinstance(a["overrides"], dict):
        a["overrides"] = json.dumps(a["overrides"])
    if sys.argv[1] == "plan":
        plan(**a)
    else:
        run(**a, index=int(sys.argv[2]), out=sys.argv[3])
