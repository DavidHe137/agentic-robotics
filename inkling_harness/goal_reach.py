import concurrent.futures as cf
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import harness as H
import prompts as P

DISTS = [3, 6, 10, 15, 20]
SCENES = [(s, t) for t in range(5) for s in ("libero_spatial", "libero_object", "libero_goal", "libero_10")]
SUCCESS_CM = 2.0
MIN_DZ_CM = -4.0
CFG = {"prompt": "guided", "proprio": True, "agent_size": 1024, "effort": 0.5, "max_tokens": 8192, "temperature": 1.0,
       "max_rounds": 10, "action_format": "delta_json"}

SYSTEM = """You control a Franka Panda robot arm with a parallel gripper in a tabletop simulator. Each turn you get the robot's state and its camera images, and you reply with one action.

{frames}

## TASK
{task}

{action}
"""


TASK_IMAGE = """The first message shows two GOAL images: the same scene from the same two cameras, taken earlier with the robot at a target pose. Move the robot so that it matches the goal images as closely as you can. Only the position of the tool point matters: keep the gripper open and the yaw as it is, and do not touch any object. You have at most {rounds} actions. When you think the robot matches the goal, reply with the single word DONE on the last line instead of an action. Your score is the distance between the tool point and its goal position when you stop."""
TASK_COORDS = TASK_IMAGE.replace("The first message shows two GOAL images: the same scene from the same two cameras, taken earlier with the robot at a target pose. Move the robot so that it matches the goal images as closely as you can.", "The first message gives a GOAL: a target position for the tool point, in the same base frame as the state. Move the tool point to it.").replace("When you think the robot matches the goal", "When you think the tool point is at the goal")
STOP = "You have at most {rounds} actions. When you think the robot matches the goal, reply with the single word DONE on the last line instead of an action. Your score is the distance between the tool point and its goal position when you stop."
NOSTOP = "The episode ends by itself after exactly {rounds} actions; you cannot end it early. Your score is the distance between the tool point and its goal position after the last action."


def episodes(kind="sweep"):
    if kind.startswith("controls"):
        return [{**e, **x} for x in ({"spec": "coords"}, {"nodone": True, "rounds": 6}) for e in episodes("groups") if e["sample"] < 2]
    if kind == "groups":
        return [{"suite": suite, "task_id": task, "trial_id": 0, "dist": 10 + 5 * (i // 2 % 2), "dz_sign": 1 - 2 * (i % 2),
                 "seed": 7000 + i, "sample": j} for j in range(8) for i, (suite, task) in enumerate(SCENES)]
    out = []
    for i, (suite, task) in enumerate(SCENES):
        for d in DISTS:
            out.append({"suite": suite, "task_id": task, "trial_id": 0, "dist": d, "seed": 1000 * i + d})
    return out


def goal_delta(d, seed, dz_sign=0):
    rng = random.Random(seed)
    if dz_sign:
        dz = dz_sign * rng.uniform(3, 7)
        a = rng.uniform(0, 2 * math.pi)
        h = math.sqrt(d * d - dz * dz)
        return np.array([h * math.cos(a), h * math.sin(a), dz])
    while True:
        v = np.array([rng.gauss(0, 1) for _ in range(3)])
        v = d * v / np.linalg.norm(v)
        if v[2] >= MIN_DZ_CM:
            return v


def xyz(state):
    return np.array([state["arm"][k] for k in ("x", "y", "z")])


def imgs(result):
    av, wr = result["images"][0], result["images"][1]
    return av.resize((CFG["agent_size"], CFG["agent_size"]), H.Image.BICUBIC), wr


class FakeModel:
    def __init__(self, goal):
        self.goal, self.n = goal, 0

    def count(self, text):
        return len(text.split())

    def sample(self, messages, *a, **k):
        self.n += 1
        txt = [c["text"] for c in messages[-1]["content"] if "Tool point" in c.get("text", "")][0]
        cur = np.array([float(t.split("=")[1]) for t in txt.split("Tool point: ")[1].split(" cm")[0].split()])
        dv = 0.8 * (self.goal - cur)
        text = "DONE" if self.n > 3 else "```json\n" + json.dumps(
            {"arm": {"x": dv[0], "y": dv[1], "z": dv[2], "roll": 0, "pitch": 0, "yaw": 0}, "gripper": {"width": 0}}) + "\n```"
        return {"thinking": "fake", "text": text, "termination": "fake", "stop_reason": "stop", "prompt_tokens": 0,
                "cache_hit": 0, "gen_tokens": 3, "latency": 0.0, "attempts": 1, "errors": []}


def run_episode(ep, out, model):
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    env_args = {k: ep[k] for k in ("suite", "task_id", "trial_id")}
    sim = H.Sim(env_args, out / "sim_log")
    first = sim.call(None)
    start = xyz(first["state"])
    dv = goal_delta(ep["dist"], ep["seed"], ep.get("dz_sign", 0))
    g = sim.call({"arm": {"x": dv[0], "y": dv[1], "z": dv[2], "roll": 0, "pitch": 0, "yaw": 0}, "gripper": {"width": 0}})
    goal = xyz(g["state"])
    goal_av, goal_wr = imgs(g)
    sim.history = []
    first = sim.call(None)
    av, wr = imgs(first)
    goal_av.resize((256, 256)).save(out / "goal_agentview.jpg")
    av.resize((256, 256)).save(out / "start_agentview.jpg")
    model = model or FakeModel(goal)
    frames = P.FRAMES.format(scale="").replace(P.WRIST_OLD, P.WRIST_NEW)
    rounds = ep.get("rounds", CFG["max_rounds"])
    task = TASK_COORDS if ep.get("spec") == "coords" else TASK_IMAGE
    if ep.get("nodone"):
        assert STOP in task
        task = task.replace(STOP, NOSTOP)
    system = SYSTEM.format(frames=frames, task=task.format(rounds=rounds), action=P.ACTION_TEXT["delta_json"])
    (out / "system_prompt.md").write_text(system)
    text, _ = P.observation_text(CFG, first["state"], {}, None, None, "")
    goal_content = [{"type": "text", "text": f"GOAL: tool point at x={goal[0]:.1f} y={goal[1]:.1f} z={goal[2]:.1f} cm"}] if ep.get("spec") == "coords" else [
        {"type": "text", "text": "GOAL (the robot at the target pose):"},
        {"type": "text", "text": "[goal agentview]"}, {"type": "image", "image": goal_av},
        {"type": "text", "text": "[goal wrist]"}, {"type": "image", "image": goal_wr}]
    turns = [{"role": "user", "content": goal_content + [
        {"type": "text", "text": "NOW:\n" + text},
        {"type": "text", "text": "[agentview]"}, {"type": "image", "image": av},
        {"type": "text", "text": "[wrist]"}, {"type": "image", "image": wr}]}]
    cur, last = start, first
    dists, gen, end, bad = [float(np.linalg.norm(goal - start))], 0, "max_rounds", 0
    for rnd in range(1, rounds + 1):
        try:
            s = model.sample([{"role": "system", "content": system}] + turns, CFG["effort"], CFG["max_tokens"],
                             CFG["temperature"], print)
        except H.ContextFull:
            end = "context"
            break
        except Exception as exc:
            end = f"api: {exc}"[:200]
            break
        gen += s["gen_tokens"]
        rec = {"round": rnd, "gen_tokens": s["gen_tokens"], "latency": s["latency"], "thinking": s["thinking"], "text": s["text"]}
        a_content = ([{"type": "thinking", "thinking": s["thinking"]}] if s["thinking"] else []) + [
            {"type": "text", "text": s["text"] or "(no answer)"}]
        lines = [l.strip() for l in (s["text"] or "").strip().splitlines() if l.strip()]
        if lines and lines[-1].strip("*`. ").upper() == "DONE" and not ep.get("nodone"):
            end = "done"
            open(out / "rounds.jsonl", "a").write(json.dumps(rec) + "\n")
            break
        action = None
        for src in (s["text"], s["thinking"][-800:]):
            try:
                action = H.parse_actions("delta_json", src, last["state"], None, 1)[0]
                break
            except Exception as exc:
                rec["parse_error"] = str(exc)[:200]
        if action is None:
            bad += 1
            open(out / "rounds.jsonl", "a").write(json.dumps(rec) + "\n")
            if bad >= 3:
                end = "parse"
                break
            turns += [{"role": "assistant", "content": a_content}, {"role": "user", "content": [{"type": "text", "text":
                      "Your last reply had no valid action, so nothing moved. Reply with an action json block, or DONE."}]}]
            continue
        bad = 0
        action.pop("_view", None)
        res = sim.call(action)
        if res["images"] is None:
            end = "budget"
            open(out / "rounds.jsonl", "a").write(json.dumps(rec) + "\n")
            break
        last, cur = res, xyz(res["state"])
        dists.append(float(np.linalg.norm(goal - cur)))
        rec.update(action=action, outcome=res["outcome"], tool=cur.round(2).tolist(), dist=round(dists[-1], 2))
        open(out / "rounds.jsonl", "a").write(json.dumps(rec) + "\n")
        print(f"{out.name} r{rnd}: {res['outcome']} dist {dists[-1]:.1f} cm (gen {s['gen_tokens']})", flush=True)
        av, wr = imgs(res)
        text, _ = P.observation_text(CFG, res["state"], {}, None, res["outcome"], "")
        turns += [{"role": "assistant", "content": a_content}, {"role": "user", "content": [
            {"type": "text", "text": text}, {"type": "text", "text": "[agentview]"}, {"type": "image", "image": av},
            {"type": "text", "text": "[wrist]"}, {"type": "image", "image": wr}]}]
    sim.close()
    av.resize((256, 256)).save(out / "final_agentview.jpg")
    summary = {**ep, "goal_outcome": g["outcome"], "start": start.round(2).tolist(), "goal": goal.round(2).tolist(),
               "final": cur.round(2).tolist(), "d_start": round(dists[0], 2), "d_final": round(dists[-1], 2),
               "d_min": round(min(dists), 2), "success": dists[-1] < SUCCESS_CM, "end": end, "moves": len(dists) - 1,
               "gen_tokens": gen, "wall_s": round(time.time() - t0, 1)}
    (out / "summary.json").write_text(json.dumps(summary))
    return summary


def run(index, n, out, fake, kind):
    mine = episodes(kind)[index::n]
    model = None if fake else H.Model()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)

    def one(ep):
        name = f"{ep['suite']}_t{ep['task_id']}_d{ep['dist']}" + (f"_s{ep['sample']}" if "sample" in ep else "") + ep.get("spec", "") + ("nodone" if ep.get("nodone") else "")
        try:
            return run_episode(ep, out / name, model)
        except Exception as exc:
            return {**ep, "success": False, "end": f"crash: {exc!r}"[:300]}

    with cf.ThreadPoolExecutor(len(mine)) as ex, open(out / "results.jsonl", "w") as f:
        for r in ex.map(one, mine):
            f.write(json.dumps(r) + "\n")
            f.flush()
    if model is not None:
        model.close()


def report(paths):
    rows = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    rows = [r for r in rows if "d_final" in r and not r["end"].startswith("api")]
    print(f"| goal distance | episodes | success (<{SUCCESS_CM:.0f} cm) | median start -> final cm | closer than start | "
          f"median best cm | moves | gen tok / ep | ends: done / max_rounds / other |")
    print("|---|---|---|---|---|---|---|---|---|")
    for d in DISTS + ["all"]:
        rs = [r for r in rows if d == "all" or r["dist"] == d]
        if not rs:
            continue
        med = lambda k: float(np.median([r[k] for r in rs]))
        k = sum(r["success"] for r in rs)
        closer = sum(r["d_final"] < r["d_start"] for r in rs)
        ends = [r["end"] for r in rs]
        print(f"| {d} | {len(rs)} | {k}/{len(rs)} ({100 * k / len(rs):.0f}%) | {med('d_start'):.1f} -> {med('d_final'):.1f} | "
              f"{closer}/{len(rs)} | {med('d_min'):.1f} | {med('moves'):.1f} | {np.mean([r['gen_tokens'] for r in rs]) / 1000:.1f}k | "
              f"{ends.count('done')} / {ends.count('max_rounds')} / {len(ends) - ends.count('done') - ends.count('max_rounds')} |")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], "--fake" in sys.argv, sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "--fake" else "sweep")
    else:
        report(sys.argv[2:])
