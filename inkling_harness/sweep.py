import concurrent.futures as cf
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as V


def jobs(variants, episodes, trials, overrides):
    out = []
    for vname in variants.split(","):
        cfg = V.get(vname.strip())
        cfg.update(json.loads(overrides or "{}"))
        for item in episodes.split(","):
            suite, task, trial = item.strip().split(":")
            for k in range(trials):
                out.append((cfg, {"suite": suite, "task_id": int(task), "trial_id": int(trial) + k}))
    return out


def plan(variants, episodes, trials, overrides, per_job):
    n = max(1, len(jobs(variants, episodes, trials, overrides)) // per_job)
    print(json.dumps(list(range(n))))


def run(variants, episodes, trials, overrides, per_job, index, out):
    import harness

    all_jobs = jobs(variants, episodes, trials, overrides)
    n = max(1, len(all_jobs) // per_job)
    mine = all_jobs[index::n]
    fake = all(cfg.get("fake") for cfg, _ in mine)
    model = harness.FakeModel() if fake else harness.Model()
    out = Path(out)

    def one(job):
        cfg, env_args = job
        name = f"{env_args['suite']}_t{env_args['task_id']}_r{env_args['trial_id']}"
        try:
            return harness.run_episode(cfg, env_args, out / cfg["name"] / name, fake=cfg.get("fake", False),
                                       model=None if cfg.get("fake") else model)
        except Exception as exc:
            return {"variant": cfg["name"], "env": env_args, "success": False, "end_reason": f"crash: {exc!r}"[:300]}

    with cf.ThreadPoolExecutor(len(mine)) as ex:
        res = list(ex.map(one, mine))
    if hasattr(model, "close"):
        model.close()
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "results.jsonl", "w") as f:
        for s in res:
            f.write(json.dumps(s) + "\n")


if __name__ == "__main__":
    a = dict(variants=os.environ["VARIANTS"], episodes=os.environ["EPISODES"], trials=int(os.environ["TRIALS"]),
             overrides=os.environ.get("OVERRIDES", ""), per_job=int(os.environ["PER_JOB"]))
    if sys.argv[1] == "plan":
        plan(**a)
    else:
        run(**a, index=int(sys.argv[2]), out=sys.argv[3])
