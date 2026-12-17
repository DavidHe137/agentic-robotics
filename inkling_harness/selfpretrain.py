"""Test-time self-pretraining on LIBERO, step 0: explore each scene with no task, write notes, rewrite them after a second look.

usage: python selfpretrain.py explore CHUNK N_CHUNKS OUT   (reads selfpretrain.json; writes OUT/notes.json, OUT/results.jsonl)
       python selfpretrain.py merge DIR... > notes.json
The notes go into the first observation of the real task (variant T1_self_notes); no weights change in step 0.
"""
import concurrent.futures as cf
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
CONF = json.loads((Path(__file__).parent / "selfpretrain.json").read_text())


def explore(index, n, out):
    import harness
    import variants as V

    tasks = CONF["tasks"].split(",")[index::n]
    cfg = V.get("T0_explore")
    model = harness.Model()
    out = Path(out)

    def one(item):
        suite, task = item.split(":")
        notes, rows = "", []
        for k, trial in enumerate(CONF["explore_trials"]):  # each round sees the notes of the round before
            c = {**cfg, "notes_text": notes}
            env = {"suite": suite, "task_id": int(task), "trial_id": int(trial)}
            try:
                res = harness.run_episode(c, env, out / f"{suite}_t{task}_round{k}", model=model)
            except Exception as exc:
                res = {"variant": cfg["name"], "env": env, "success": False, "end_reason": f"crash: {exc!r}"[:300]}
            res["round"] = k
            rows.append(res)
            if len(res.get("notes", "")) >= 800:  # a rewrite that collapsed into an action keeps the round before
                notes = res["notes"]
        return item, notes, rows

    out.mkdir(parents=True, exist_ok=True)
    found = {}
    with cf.ThreadPoolExecutor(len(tasks)) as ex, open(out / "results.jsonl", "w") as f:
        for item, notes, rows in ex.map(one, tasks):
            found[item] = notes
            for r in rows:
                f.write(json.dumps(r) + "\n")
    (out / "notes.json").write_text(json.dumps(found, indent=1))
    model.close()


if __name__ == "__main__":
    if sys.argv[1] == "explore":
        explore(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        merged = {}
        for d in sys.argv[2:]:
            for p in Path(d).rglob("notes.json"):
                merged.update(json.loads(p.read_text()))
        print(json.dumps(merged, indent=1))
