import concurrent.futures as cf
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as V


def jobs(variants, episodes, trials, overrides, samples=1, done=""):
    finished = set()
    if done:
        for line in open(Path(__file__).parent / done):
            r = json.loads(line)
            e = r["env"]
            finished.add((r["variant"], e["suite"], e["task_id"], e["trial_id"], r.get("sample", 0)))
    out = []
    for vname in variants.split(","):
        cfg = V.get(vname.strip())
        cfg.update(json.loads(overrides or "{}"))
        for item in episodes.split(","):
            suite, task, trial = item.strip().split(":")
            for k in range(trials):
                for j in range(samples):
                    if (cfg["name"], suite, int(task), int(trial) + k, j) in finished:
                        continue
                    out.append((cfg, {"suite": suite, "task_id": int(task), "trial_id": int(trial) + k, "sample": j}))
    return out


def plan(variants, episodes, trials, overrides, per_job, samples, max_parallel, done):
    n = max(1, -(-len(jobs(variants, episodes, trials, overrides, samples, done)) // per_job))
    print(f"chunks={json.dumps(list(range(n)))}")
    print(f"max_parallel={max_parallel}")


def run(variants, episodes, trials, overrides, per_job, samples, max_parallel, done, index, out):
    import harness

    all_jobs = jobs(variants, episodes, trials, overrides, samples, done)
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

    out.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(len(mine)) as ex, open(out / "results.jsonl", "w") as f:
        for res in ex.map(one, mine):
            f.write(json.dumps(res) + "\n")
            f.flush()
    if hasattr(model, "close"):
        model.close()


if __name__ == "__main__":
    conf = json.loads((Path(__file__).parent / "sweep.json").read_text())
    a = {k: os.environ.get(k.upper()) or conf[k] for k in conf}
    a.setdefault("done", "")
    for k in ("trials", "samples", "per_job", "max_parallel"):
        a[k] = int(a[k])
    if isinstance(a["overrides"], dict):
        a["overrides"] = json.dumps(a["overrides"])
    if sys.argv[1] == "plan":
        plan(**a)
    else:
        run(**a, index=int(sys.argv[2]), out=sys.argv[3])
