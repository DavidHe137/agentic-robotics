import ast, base64, io, json, os, re, sys
from pathlib import Path

RUN, EVAL, OUT = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
MAX_EPS = int(sys.argv[4]) if len(sys.argv) > 4 else 30
CFG = json.load(open(RUN / "config.json"))
os.environ.setdefault("LIFT_TASK", CFG.get("task", "Lift"))
import env as E

SRC = open(Path(__file__).with_name("run.py")).read()
SYSTEM = ast.literal_eval(re.search(r'SYSTEM = (""".*?""")', SRC, re.S).group(1)) % (E.INSTRUCTIONS[E.TASK], CFG["max_actions"])
if E.YAW:
    SYSTEM = SYSTEM.replace('"gripper": "open" or "close"}', '"dyaw": degrees, "gripper": "open" or "close"}').replace(
        "The arm moves by (dx, dy, dz)", "The arm moves by (dx, dy, dz) and turns the gripper by dyaw about the vertical axis")
MOTION_EVERY, MOTION_PX = 4, 160


def jpg(im, q=72):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return base64.b64encode(b.getvalue()).decode()


def obs_text(s, k):
    return f"Action {k}. Tool point: x={s['x']} y={s['y']} z={s['z']} cm" + (f", yaw={s['yaw']} deg" if E.YAW else "") + \
        f". Gripper {s['gripper']}, width {s['width']} cm."


rows = [json.loads(l) for l in open(RUN / f"{EVAL}.jsonl")]
fails = [r for r in rows if not r["success"]]
pick = fails[:MAX_EPS // 2] + [r for r in rows if r["success"]][:MAX_EPS - min(len(fails), MAX_EPS // 2)]
pick = sorted(pick, key=lambda r: r["seed"])
L = E.Lift()
motion = []
step0 = L.env.step


def hooked(a):
    r = step0(a)
    hooked.n += 1
    if hooked.n % MOTION_EVERY == 0:
        im = L.env.sim.render(camera_name="agentview", width=MOTION_PX, height=MOTION_PX)[::-1]
        motion.append(jpg(E.Image.fromarray(im.copy()), 60))
    return r


hooked.n = 0
L.env.step = hooked
name = f"{RUN.name}/{EVAL}"
dest = OUT / RUN.name / EVAL
dest.mkdir(parents=True, exist_ok=True)
eps = []
for r in pick:
    o = L.reset(r["seed"])
    motion.clear()
    steps, drift = [], 0.0
    for x in r["log"]:
        s = o["state"]
        drift = max(drift, max(abs(s[k] - x["state"][k]) for k in ("x", "y", "z")))
        m0 = len(motion)
        steps.append({"k": x["k"], "obs": obs_text(s, x["k"]), "logged_state": x["state"], "images": [jpg(i) for i in o["images"]],
                      "thinking": x.get("thinking", ""), "text": x.get("text", ""), "action": x["action"]})
        a = x["action"] or {"dx": 0.0, "dy": 0.0, "dz": 0.0, "gripper": s["gripper"].replace("closed", "close")}
        o = L.step(a)
        steps[-1]["motion"] = motion[m0:]
    final = {"state": o["state"], "images": [jpg(i) for i in o["images"]], "success": o["success"]}
    json.dump({"run": name, "task": E.TASK, "seed": r["seed"], "success": r["success"], "replay_success": o["success"],
               "drift_cm": round(drift, 2), "system": SYSTEM, "steps": steps, "final": final}, open(dest / f"{r['seed']}.json", "w"))
    eps.append({"seed": r["seed"], "success": r["success"], "replay_success": o["success"], "actions": r["actions"],
                "gen_tokens": r["gen_tokens"], "drift_cm": round(drift, 2)})
    print(name, r["seed"], r["success"], o["success"], round(drift, 2), flush=True)
json.dump({"run": RUN.name, "eval": EVAL, "task": E.TASK, "n": len(rows), "success": sum(r["success"] for r in rows), "episodes": eps,
           "config": CFG}, open(dest / "index.json", "w"))
