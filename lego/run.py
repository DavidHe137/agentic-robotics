import concurrent.futures as cf
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import numpy as np
import tinker
from tinker_cookbook import renderers, tokenizer_utils
from tinker_cookbook.rl.data_processing import _flat_ob_to_model_input, _flatten_chunks

from env import COLORS, H, N_LOOSE, P, PLATE, PLATE_H, PLATE_N, Lego, canon

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
C = {"mode": "build", "seeds": "0:48", "plan": 0, "poses": 0, "close": 0, "max_actions": 24, "max_tokens": 8192, "parallel": 12, "push": "", "frames": 4, "minutes": 270}
C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
OUT = Path(sys.argv[1])
END, CONTEXT = 200006, 65536
T0 = time.time()
SIM, FILE, TL = threading.Lock(), threading.Lock(), threading.local()
TOK = tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini")
RENDERER = renderers.get_renderer("tml_v0", TOK)
S = PLATE_N * P / 2

SCENE = """The table has loose 2x4 toy bricks (red, blue, green or yellow), a gray studded base plate, and an example tower of three stacked bricks near the front camera.
Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up, and z is the height above the table.
%s
One stud is 1.6 cm. A brick is 6.4 cm long (4 studs), 3.2 cm wide (2 studs) and 1.9 cm high."""
READ = SCENE + """
Look at the example tower. Describe its three bricks from bottom to top, one JSON object per line on the last three lines:
{"color": color, "along": "x" or "y", "x": studs, "y": studs}
"along" is the axis that the brick's long side follows. "x" and "y" are how many studs the brick's lowest-x, lowest-y corner is shifted from that corner of the bottom brick, so the bottom brick has x 0 and y 0."""
BUILD = """You control a Franka robot arm with a parallel gripper. Task: build a copy of the example tower on the gray base plate, with the same colors, order, directions and stud offsets. The copy may stand anywhere on the plate. Do not touch the example tower.
""" + SCENE + """
The plate covers x from %.1f to %.1f and y from %.1f to %.1f, and its top is at z=%.1f. Loose bricks lie flat, with their center at z=1.0. On the plate, brick centers are at z=1.6, 3.5 and 5.4 for layers 1, 2 and 3.
Each turn you see two camera images (first the front camera, then the wrist camera) and the gripper's tool point in cm and yaw in degrees. At yaw 0 the fingers open along y, which fits a brick whose long side is along x. At yaw 90 or -90 they fit a brick whose long side is along y. Positive yaw turns counterclockwise seen from above.
To grasp a brick, the tool point must be at the center of the brick and the yaw must match its long side when the gripper closes. To attach a brick, open the gripper when the brick sits on the studs below it, less than 0.5 cm from a stud position and less than 10 degrees off. Attached bricks cannot be removed.
Move above a brick first, then straight down. Lift a held brick to z=10 or more before moving sideways.
Before each move, compute the x and y of the place you are moving to from where it appears in the front image and the camera pose above.
%sReply with one JSON action on the last line: {"dx": cm, "dy": cm, "dz": cm, "dyaw": degrees, "gripper": "open" or "close"}. The arm moves by (dx, dy, dz) and turns by dyaw at the same time, then sets the gripper.
The episode ends when the copy is finished, or after %d actions."""


def camera(env):
    sim = env.env.sim
    c = sim.model.camera_name2id("agentview")
    p = (sim.data.cam_xpos[c] - [0, 0, env.env.table_offset[2]]) * 100
    d = -sim.data.cam_xmat[c].reshape(3, 3)[:, 2] + 0.0
    return "The front camera is at x=%.1f y=%.1f z=%.1f cm, looks along the direction (%.2f, %.2f, %.2f) and has a %.0f degree field of view." % (*p, *d, sim.model.cam_fovy[c])


def objects(text):
    out = []
    for m in re.findall(r"\{[^{}]*\}", text):
        try:
            out.append(json.loads(m))
        except ValueError:
            pass
    return out


def action(text):
    for a in reversed(objects(text)):
        try:
            return {**{k: float(a.get(k, 0)) for k in ("dx", "dy", "dz", "dyaw")}, "gripper": a["gripper"]}
        except (KeyError, TypeError, ValueError):
            pass


def sample(sampler, prompt):
    for attempt in range(8):
        try:
            toks = list(sampler.sample(prompt, 1, tinker.SamplingParams(max_tokens=min(C["max_tokens"], CONTEXT - prompt.length - 1), temperature=1.0,
                                                                       stop=RENDERER.get_stop_sequences())).result(timeout=900).sequences[0].tokens)
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(2 ** attempt)
    c = RENDERER.parse_response(toks)[0]["content"]
    if isinstance(c, str):
        return toks, c, ""
    return toks, "".join(x.get("text", "") for x in c if x.get("type") == "text"), "".join(x.get("thinking", "") for x in c if x.get("type") == "thinking")


def message(images, text):
    return {"role": "user", "content": [{"type": "image", "image": i} for i in images] + [{"type": "text", "text": text}]}


def reset(seed):
    if not hasattr(TL, "env"):
        TL.env = Lego()
    return TL.env, TL.env.reset(seed)


def read(sampler, seed):
    with SIM:
        env, o = reset(seed)
        if C["close"]:
            env.closeup()
            env.env.sim.forward()
            o = env.observe()
        system, truth = READ % camera(env), env.build
    prompt = RENDERER.build_generation_prompt([{"role": "system", "content": system}, message(o["images"][:1], "Describe the example tower.")], effort=0.5)
    toks, text, thinking = sample(sampler, prompt)
    st = {"seed": seed, "truth": truth, "gen_tokens": len(toks), "prompt_tokens": prompt.length, "colors": 0, "along": 0, "offsets": 0, "exact": 0, "text": text[-400:], "thinking": thinking[-1500:]}
    try:
        got = [{"color": b["color"], "along": b["along"], "x": int(b["x"]), "y": int(b["y"])} for b in objects(text)[-3:]]
        same = lambda *ks: int(all(g[k] == t[k] for g, t in zip(got, truth, strict=True) for k in ks))
        st.update(colors=same("color"), along=same("along"), offsets=same("x", "y"), exact=int(canon(got) == canon(truth)), got=got)
    except (KeyError, TypeError, ValueError):
        st["bad"] = 1
    return st


def observation(env, o, k):
    s = o["state"]
    text = f"Action {k}. Tool point: x={s['x']} y={s['y']} z={s['z']} cm, yaw={s['yaw']}. Gripper {s['gripper']}, width {s['width']} cm."
    if C["poses"]:
        for i in range(N_LOOSE):
            p, yaw, _ = env.pose(i)
            text += "\n%s brick%s: center x=%.1f y=%.1f z=%.1f, long side at yaw %.0f." % (env.colors[i], " (attached)" if i in env.pinned else "", *(p * 100), yaw)
    return message(o["images"], text)


def build(sampler, seed):
    with SIM:
        env, o = reset(seed)
        plan = ""
        if C["plan"]:
            plan = "Place these bricks, from bottom to top:\n" + "".join(
                "%d. %s, center x=%.1f y=%.1f z=%.1f, long side along %s.\n" % (k + 1, b["color"], *(env.goal(k)[0] * 100), b["along"]) for k, b in enumerate(env.build))
        system = BUILD % (camera(env), *((np.array([PLATE[0] - S, PLATE[0] + S, PLATE[1] - S, PLATE[1] + S, PLATE_H])) * 100), plan, C["max_actions"])
        msgs = [{"role": "system", "content": system}, observation(env, o, 1)]
    st = {"seed": seed, "truth": env.build, "correct": 0, "attached": 0, "success": False, "end": "actions", "grasps": 0, "parse_fail": 0, "gen_tokens": 0}
    turns, log, t0 = [], [], time.time()
    for k in range(C["max_actions"]):
        if seed < int(C["seeds"].split(":")[0]) + C["frames"]:
            o["images"][0].resize((384, 384)).save(OUT / f"seed{seed}_{k:02d}.jpg")
        prompt = RENDERER.build_generation_prompt(msgs, effort=0.5)
        if turns and turns[-1][1][-1] == END:
            new = _flatten_chunks(prompt.chunks)
            ends = [i for i, x in enumerate(new) if x == END]
            prompt = _flat_ob_to_model_input(_flatten_chunks(turns[-1][0].chunks) + turns[-1][1] + new[ends[len(turns) - 1] + 1:])
        if prompt.length > CONTEXT - 1000:
            st["end"] = "context"
            break
        if time.time() - T0 > C["minutes"] * 60:
            st["end"] = "time"
            break
        toks, text, thinking = sample(sampler, prompt)
        a = action(text) or action(thinking[-400:])
        turns.append((prompt, toks))
        st["gen_tokens"] += len(toks)
        st["parse_fail"] += a is None
        log.append({"state": o["state"], "attached": o["attached"], "correct": o["correct"], "prompt": prompt.length, "tokens": len(toks), "thinking": thinking[-1200:], "text": text[-300:], "action": a})
        with SIM:
            o = env.step(a) if a else env.observe()
            st["grasps"] += bool(a and a["gripper"] == "close" and log[-1]["state"]["gripper"] == "open" and 2.0 < o["state"]["width"] < 4)
            msg = observation(env, o, k + 2)
        if a is None:
            msg["content"][-1]["text"] = "Your last reply had no valid JSON action, so the arm did not move. " + msg["content"][-1]["text"]
        if o["success"]:
            st["end"] = "done"
            break
        msgs += [{"role": "assistant", "content": text}, msg]
    if seed < int(C["seeds"].split(":")[0]) + C["frames"]:
        o["images"][0].resize((384, 384)).save(OUT / f"seed{seed}_{len(log):02d}.jpg")
    with SIM:
        st.update(correct=o["correct"], attached=o["attached"], success=o["success"], actions=len(log), seconds=round(time.time() - t0),
                  placed=env.placed(), state=o["state"], bricks=[[env.colors[i], *np.round(env.pose(i)[0] * 100, 1).tolist()] for i in range(N_LOOSE)])
    return {**st, "log": log}


def expert(sampler, seed):
    with SIM:
        env, o = reset(seed)
        for k in range(C["max_actions"]):
            o = env.step(env.expert())
            if o["success"]:
                break
        return {"seed": seed, "correct": o["correct"], "attached": o["attached"], "success": o["success"], "actions": k + 1}


def push():
    if C["push"]:
        os.system(f"cd {OUT.parent.parent} && git add {OUT.parent.name}/{OUT.name} && git commit -qm progress; git pull -q --rebase origin {C['push']} && git push -q origin HEAD:{C['push']}")


def one(sampler, seed):
    r = {"read": read, "build": build, "expert": expert}[C["mode"]](sampler, seed)
    with FILE:
        with open(OUT / "episodes.jsonl", "a") as f:
            f.write(json.dumps(r) + "\n")
        print({k: v for k, v in r.items() if k in ("seed", "colors", "along", "offsets", "exact", "correct", "attached", "grasps", "end", "actions", "gen_tokens", "prompt_tokens", "seconds")}, flush=True)
    return r


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    service = tinker.ServiceClient()
    sampler = service.create_sampling_client(base_model=MODEL)
    sampler = sampler.result() if hasattr(sampler, "result") else sampler
    a, b = map(int, C["seeds"].split(":"))
    with cf.ThreadPoolExecutor(C["parallel"]) as pool:
        rows = list(pool.map(lambda s: one(sampler, s), range(a, b)))
    keys = ("colors", "along", "offsets", "exact", "success", "correct", "attached", "grasps", "actions", "parse_fail", "gen_tokens")
    summary = {**C, "img": os.environ.get("LEGO_IMG"), "n": len(rows), "mean": {k: round(float(np.mean([r[k] for r in rows])), 3) for k in keys if k in rows[0]}}
    if C["mode"] == "build":
        summary["correct_hist"] = [sum(r["correct"] == k for r in rows) for k in range(4)]
        summary["ends"] = {e: sum(r["end"] == e for r in rows) for e in {r["end"] for r in rows}}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary), flush=True)
    push()
    service.close("success")
