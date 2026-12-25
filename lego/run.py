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

from env import COLORS, H, N_LOOSE, P, PLATE, PLATE_H, PLATE_N, REF, Lego, canon, cells, center, wrap

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
C = {"mode": "build", "seeds": "0:48", "plan": 0, "poses": 0, "close": 0, "think": 1, "square": 0, "view": "front", "hint": 0, "max_actions": 30, "max_tokens": 16384, "parallel": 12, "push": "", "frames": 4, "minutes": 270}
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
HINT = "\nThe camera looks down at 45 degrees, so height looks like distance: a brick one layer higher appears about 1.2 studs farther from the camera (higher in the image) than it really is. Correct for this when you work out x.\n"
BRICK = "One stud is 1.6 cm. A brick is 6.4 cm long (4 studs), 3.2 cm wide (2 studs) and 1.9 cm high."
AXES = "Axes: +x points toward the front camera (down in the image), +y points to the right in the image, +z points up, and z is the height above the table. %s"
STEP = """You see two pictures of a toy brick build, before and after one 2x4 brick was added on top.
""" + AXES + "\n" + BRICK + """
Say which brick was added. Reply with one JSON object on the last line: {"color": color, "along": "x" or "y", "x": studs, "y": studs}
"along" is the axis that the new brick's long side follows. "x" and "y" are how many studs the new brick's lowest-x, lowest-y corner is shifted from that corner of the brick directly below it."""
LOCATE = """The picture shows a table with loose 2x4 toy bricks lying flat, a gray studded base plate and a small tower.
""" + AXES + "\n" + BRICK + """ The center of a loose brick is at z=0.9.
Find the loose %s brick. Reply with one JSON object on the last line: {"x": cm, "y": cm, "yaw": degrees}
"x" and "y" are the position of its center. "yaw" is the direction of its long side, from -90 to 90: 0 when it is along x, 90 when it is along y, and positive counterclockwise seen from above."""
POINT = """The picture shows a table with loose 2x4 toy bricks lying flat, a gray studded base plate and a small tower.
Point to the center of the loose %s brick. Reply with one JSON object on the last line: {"u": u, "v": v}
"u" runs from 0 (left edge) to 1000 (right edge) and "v" from 0 (top edge) to 1000 (bottom edge)."""
POINT_COLOR = """The picture shows a table with loose 2x4 toy bricks lying flat, a gray studded base plate and a small tower.
There are %d loose %s bricks. Point to the center of each of them. Do not include the tower. Reply with one JSON object per brick, one per line on the last lines: {"u": u, "v": v}
"u" runs from 0 (left edge) to 1000 (right edge) and "v" from 0 (top edge) to 1000 (bottom edge)."""
LOCATE_COLOR = """The picture shows a table with loose 2x4 toy bricks lying flat, a gray studded base plate and a small tower.
""" + AXES + "\n" + BRICK + """ The center of a loose brick is at z=0.9.
There are %d loose %s bricks. Find the center of each of them. Do not include the tower. Reply with one JSON object per brick, one per line on the last lines: {"x": cm, "y": cm}"""
YAW = """The picture shows a table with loose 2x4 toy bricks lying flat, a gray studded base plate and a small tower.
""" + AXES + """
Look at the loose %s brick whose center is at u=%.0f, v=%.0f in the picture, where u runs from 0 (left edge) to 1000 (right edge) and v from 0 (top edge) to 1000 (bottom edge). Reply with one JSON object on the last line: {"yaw": degrees}
"yaw" is the direction of its long side, from -90 to 90: 0 when it is along x, 90 when it is along y, and positive counterclockwise seen from above."""
FIXED = "Axes: x and y lie in the table surface and +z points up. z is the height above the table. "
TARGET = """The picture shows a table with loose 2x4 toy bricks, and a gray studded base plate with a %s brick attached to it.
""" + AXES + "\n" + BRICK + """ The center of the attached brick is at z=1.6.
Another 2x4 brick will go on top of the attached %s brick, with its long side along %s, and with its lowest-x, lowest-y corner shifted by %d studs in x and %d studs in y from that corner of the attached brick.
Where will the center of the new brick be? Reply with one JSON object on the last line: {"x": cm, "y": cm}"""
CHECK = """The first picture shows an example tower of three 2x4 toy bricks. The second picture shows a copy of it that a robot built on a gray studded base plate. The robot has just placed the top brick, and the two bricks below it are correct.
""" + BRICK + """
Decide whether the top brick of the copy is right: the same color, the same direction, on the same studs as in the example, and pressed fully onto the studs below it. Compare how the bricks overlap, not where the towers stand.
Reply with one JSON object on the last line: {"correct": true or false, "problem": problem}
"problem" is one of "none", "color", "direction", "position" or "not pressed on"."""
PROBLEMS = {"none": "none", "color": "color", "turned": "direction", "one stud off": "position", "half a stud off": "not pressed on"}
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
    direct = [] if C["think"] else [200001, 200008, 200010, 200001, 200004] + TOK.encode('{"', add_special_tokens=False)
    if direct:
        prompt = _flat_ob_to_model_input(_flatten_chunks(prompt.chunks) + direct)
    for attempt in range(8):
        try:
            toks = list(sampler.sample(prompt, 1, tinker.SamplingParams(max_tokens=min(C["max_tokens"], CONTEXT - prompt.length - 1), temperature=1.0,
                                                                       stop=RENDERER.get_stop_sequences())).result(timeout=900).sequences[0].tokens)
            break
        except Exception as exc:
            print("sample error", repr(exc)[:200], flush=True)
            time.sleep(2 ** attempt)
    c = RENDERER.parse_response(direct + toks)[0]["content"]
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
            o["images"] = [env.closeup(square=C["square"])]
        system, truth = READ.replace("\nLook at", (HINT if C["hint"] else "\n") + "Look at") % camera(env), env.build
    prompt = RENDERER.build_generation_prompt([{"role": "system", "content": system}, message(o["images"][:1], "Describe the example tower.")], effort=0.5 * C["think"])
    toks, text, thinking = sample(sampler, prompt)
    st = {"seed": seed, "truth": truth, "gen_tokens": len(toks), "prompt_tokens": prompt.length, "colors": 0, "along": 0, "offsets": 0, "exact": 0, "text": text[-400:], "thinking": thinking[-1500:]}
    try:
        got = [{"color": b["color"], "along": b["along"], "x": int(b["x"]), "y": int(b["y"])} for b in objects(text)[-3:]]
        same = lambda *ks: int(all(g[k] == t[k] for g, t in zip(got, truth, strict=True) for k in ks))
        st.update(colors=same("color"), along=same("along"), offsets=same("x", "y"), exact=int(canon(got) == canon(truth)), got=got)
    except (KeyError, TypeError, ValueError):
        st["bad"] = 1
    return st


def ask(sampler, seed, system, images, truth, score):
    prompt = RENDERER.build_generation_prompt([{"role": "system", "content": system}, message(images, "Answer the question.")], effort=0.5 * C["think"])
    toks, text, thinking = sample(sampler, prompt)
    st = {"seed": seed, "truth": truth, "gen_tokens": len(toks), "text": text[-300:], "thinking": thinking[-1500:]}
    try:
        got = objects(text)[-1]
        return {**st, "got": got, **score(got)}
    except (IndexError, KeyError, TypeError, ValueError):
        return {**st, "bad": 1}


def step(sampler, seed):
    with SIM:
        env, _ = reset(seed)
        n, corner = 1 + seed % 2, REF - env.mid(env.build)
        images = []
        for k in (n, n + 1):
            env.show(env.build[:k], corner, 0)
            images.append(env.closeup(square=C["square"]))
        new, old = env.build[n], env.build[n - 1]
        truth = {"color": new["color"], "along": new["along"], "x": new["x"] - old["x"], "y": new["y"] - old["y"]}
        system = STEP.replace("\nSay which", (HINT if C["hint"] else "\n") + "Say which") % camera(env)
    return ask(sampler, seed, system, images, truth, lambda g: {
        "color": int(g["color"] == truth["color"]), "along": int(g["along"] == truth["along"]), "offset": int((int(g["x"]), int(g["y"])) == (truth["x"], truth["y"])),
        "near": int(max(abs(int(g[k]) - truth[k]) for k in "xy") <= 1), "exact": int(all(g[k] == truth[k] for k in truth)), "layer": n + 1})


def views(env, images, system, seed):
    if C["view"] == "front":
        return images, system
    facts = camera(env)
    if C["view"] == "nofacts":
        return images, re.sub(r" The center of (a loose|the attached) brick is at z=\S+", "", system.replace(facts, ""))
    rng = np.random.default_rng([seed, 3])
    az, el = np.radians(rng.choice([-1, 1]) * rng.uniform(25, 60)), np.radians(rng.uniform(35, 60))
    moved = env.look((0.03, 0.03, 0), 0.8 * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)]), 50)
    new = camera(env)
    if C["view"] == "two":
        return images + [moved], system.replace(facts, "The first picture is from the front camera and the second is from a side camera. The image directions above are for the first. " + facts + new.replace("The front", " The side"))
    return [moved], re.sub(r"Axes: .*? table\. ", FIXED, system).replace(facts, new.replace("front camera", "camera"))


def loose(env):
    return next((i for i in range(N_LOOSE) if env.colors.count(env.colors[i]) == 1), None)


def point(sampler, seed):
    with SIM:
        env, o = reset(seed)
        i = loose(env)
        if i is None:
            return None
        p = env.pose(i)[0]
        images, system = views(env, o["images"][:1], POINT % env.colors[i], seed)
        u, v = env.pixel(p)
        sim = env.env.sim
        c = sim.model.camera_name2id("agentview")
        eye, R, f = (sim.data.cam_xpos[c] - [0, 0, env.env.table_offset[2]]) * 100, sim.data.cam_xmat[c].reshape(3, 3).copy(), 500 / np.tan(np.radians(sim.model.cam_fovy[c]) / 2)

    def score(g):
        ray = R @ [float(g["u"]) - 500, 500 - float(g["v"]), -f]
        hit = eye + ray * (p[2] * 100 - eye[2]) / ray[2]
        dx, dy = float(hit[0] - p[0] * 100), float(hit[1] - p[1] * 100)
        return {"du": float(g["u"]) - u, "dv": float(g["v"]) - v, "dx": dx, "dy": dy, "err": float(np.hypot(dx, dy)), "within_1cm": int(np.hypot(dx, dy) < 1), "within_snap": int(max(abs(dx), abs(dy)) < 0.5)}
    return ask(sampler, seed, system, images, {"u": u, "v": v}, score)


def locate(sampler, seed):
    with SIM:
        env, o = reset(seed)
        i = loose(env)
        if i is None:
            return None
        p, yaw, _ = env.pose(i)
        truth = {"x": p[0] * 100, "y": p[1] * 100, "yaw": yaw}
        images, system = views(env, o["images"][:1], LOCATE % (camera(env), env.colors[i]), seed)

    def score(g):
        dx, dy, dyaw = float(g["x"]) - truth["x"], float(g["y"]) - truth["y"], wrap(float(g["yaw"]) - truth["yaw"], 180)
        return {"dx": dx, "dy": dy, "err": float(np.hypot(dx, dy)), "dyaw": float(dyaw), "within_1cm": int(np.hypot(dx, dy) < 1), "within_snap": int(max(abs(dx), abs(dy)) < 0.5), "yaw_within_10": int(abs(dyaw) < 10)}
    return ask(sampler, seed, system, images, truth, score)


def target(sampler, seed):
    with SIM:
        env, _ = reset(seed)
        low, top = env.build[:2]
        rng = np.random.default_rng([seed, 1])
        corner = PLATE - S + rng.integers(3, PLATE_N - 5, 2) * P
        env.show([low], corner, PLATE_H)
        env.env.sim.forward()
        c = (corner + center(top)) * 100
        truth = {"x": float(c[0]), "y": float(c[1])}
        system, images = TARGET % (low["color"], camera(env), low["color"], top["along"], top["x"], top["y"]), env.images()[:1]
        images, system = views(env, images, system, seed)

    def score(g):
        dx, dy = float(g["x"]) - truth["x"], float(g["y"]) - truth["y"]
        return {"dx": dx, "dy": dy, "err": float(np.hypot(dx, dy)), "within_snap": int(max(abs(dx), abs(dy)) < 0.5), "within_1cm": int(np.hypot(dx, dy) < 1)}
    return ask(sampler, seed, system, images, truth, score)


def check(sampler, seed):
    with SIM:
        env, _ = reset(seed)
        rng = np.random.default_rng([seed, 2])
        kind = "none" if seed % 2 else list(PROBLEMS)[1 + seed // 2 % 4]
        first = env.closeup(square=C["square"])
        below, top = env.build[1], dict(env.build[2])
        if kind == "color":
            top["color"] = str(rng.choice([c for c in COLORS if c != top["color"]]))
        if kind == "half a stud off":
            top["slip"], top["lift"] = [float(v) for v in rng.permutation([rng.choice([-0.5, 0.5]), 0])], 0.2
        if kind == "one stud off":
            opts = [{**top, "x": top["x"] + i, "y": top["y"] + j} for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            opts = [b for b in opts if cells(b) & cells(below)]
            top = opts[rng.integers(len(opts))]
        if kind == "turned":
            along = "x" if top["along"] == "y" else "y"
            opts = [{**top, "along": along, "x": top["x"] + i, "y": top["y"] + j} for i in range(-2, 4) for j in range(-2, 4)]
            opts = [b for b in opts if cells(b) & cells(below)]
            top = opts[rng.integers(len(opts))]
        copy = env.build[:2] + [top]
        corner = PLATE - S + np.round(PLATE_N / 2 - env.mid(copy) / P) * P
        env.show(copy, corner, PLATE_H)
        second = env.closeup((*PLATE, PLATE_H + 1.5 * H), C["square"])
    if seed < 8 and OUT.exists():
        for name, im in (("example", first), ("copy", second)):
            im.resize((512, 512)).save(OUT / f"seed{seed}_{name}.jpg")
    return ask(sampler, seed, CHECK, [first, second], {"kind": kind, "top": top}, lambda g: {
        "kind": kind, "said_correct": int(g["correct"] is True), "right": int((g["correct"] is True) == (kind == "none")), "named": int(g["problem"] == PROBLEMS[kind])})


def observation(env, o, k):
    s = o["state"]
    text = f"Action {k}. Tool point: x={s['x']} y={s['y']} z={s['z']} cm, yaw={s['yaw']}. Gripper {s['gripper']}, width {s['width']} cm."
    if C["poses"] == 1:
        for i in range(N_LOOSE):
            p, yaw, _ = env.pose(i)
            text += "\n%s brick%s: center x=%.1f y=%.1f z=%.1f, long side at yaw %.0f." % (env.colors[i], " (attached)" if i in env.pinned else "", *(p * 100), yaw)
    return message(o["images"], text)


def pointed(sampler, env, o):
    with SIM:
        true = [env.pose(i) for i in range(N_LOOSE)]
        colors, facts = list(env.colors), camera(env)
        sim = env.env.sim
        c = sim.model.camera_name2id("agentview")
        eye, R, f = (sim.data.cam_xpos[c] - [0, 0, env.env.table_offset[2]]) * 100, sim.data.cam_xmat[c].reshape(3, 3).copy(), 500 / np.tan(np.radians(sim.model.cam_fovy[c]) / 2)
    out, tokens = [], 0

    def answers(system, n, keys):
        nonlocal tokens
        got = []
        for attempt in range(3):
            prompt = RENDERER.build_generation_prompt([{"role": "system", "content": system}, message(o["images"][:1], "Answer the question.")], effort=0.5 * C["think"])
            toks, text, _ = sample(sampler, prompt)
            tokens += len(toks)
            try:
                got = [{k: float(g[k]) for k in keys} for g in objects(text)]
            except (KeyError, TypeError, ValueError):
                continue
            if len(got) == n:
                break
        return got[:n]

    for color in sorted(set(colors)):
        n = colors.count(color)
        cm = C["poses"] == 5
        for g in answers(LOCATE_COLOR % (facts, n, color), n, ("x", "y")) if cm else answers(POINT % color if n == 1 else POINT_COLOR % (n, color), n, ("u", "v")):
            if cm:
                hit = np.array([g["x"], g["y"], true[0][0][2] * 100])
                q = (hit - eye) @ R
                g = {"u": 500 - f * q[0] / q[2], "v": 500 + f * q[1] / q[2]}
            else:
                ray = R @ [g["u"] - 500, 500 - g["v"], -f]
                hit = eye + ray * (true[0][0][2] * 100 - eye[2]) / ray[2]
            near = min(range(N_LOOSE), key=lambda i: np.hypot(*(true[i][0][:2] * 100 - hit[:2])))
            for y in answers(YAW % (facts, color, g["u"], g["v"]), 1, ("yaw",)):
                out.append({"color": color, "x": float(hit[0]), "y": float(hit[1]), "yaw": y["yaw"], "near": near, "near_color": colors[near],
                            "err": float(np.hypot(*(true[near][0][:2] * 100 - hit[:2]))), "dyaw": float(wrap(y["yaw"] - true[near][1], 180)), "true_yaw": float(true[near][1])})
    return out, tokens


def build(sampler, seed):
    with SIM:
        env, o = reset(seed)
        found, tokens = [], 0
        if C["poses"] == 2:
            found = [{"color": env.colors[i], "x": env.pose(i)[0][0] * 100, "y": env.pose(i)[0][1] * 100, "yaw": env.pose(i)[1]} for i in range(N_LOOSE)]
    if C["poses"] > 2:
        found, tokens = pointed(sampler, env, o)
    with SIM:
        plan = ""
        if C["plan"]:
            plan = "Place these bricks, from bottom to top:\n" + "".join(
                "%d. %s, center x=%.1f y=%.1f z=%.1f, long side along %s.\n" % (k + 1, b["color"], *(env.goal(k)[0] * 100), b["along"]) for k, b in enumerate(env.build))
        system = BUILD % (camera(env), *((np.array([PLATE[0] - S, PLATE[0] + S, PLATE[1] - S, PLATE[1] + S, PLATE_H])) * 100), plan, C["max_actions"])
        first = observation(env, o, 1)
        first["content"][-1]["text"] += "".join("\n%s brick: center x=%.1f y=%.1f z=1.0, long side at yaw %.0f." % (b["color"], b["x"], b["y"], b["true_yaw"] if C["poses"] == 4 else b["yaw"]) for b in found)
        msgs = [{"role": "system", "content": system}, first]
    st = {"seed": seed, "truth": env.build, "correct": 0, "attached": 0, "success": False, "end": "actions", "grasps": 0, "parse_fail": 0, "gen_tokens": tokens, "found": found, "point_tokens": tokens}
    turns, log, t0 = [], [], time.time()
    for k in range(C["max_actions"]):
        if seed < int(C["seeds"].split(":")[0]) + C["frames"]:
            o["images"][0].resize((384, 384)).save(OUT / f"seed{seed}_{k:02d}.jpg")
        prompt = RENDERER.build_generation_prompt(msgs, effort=0.5 * C["think"])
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
            turns.pop()
            continue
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
    r = {"read": read, "step": step, "point": point, "locate": locate, "target": target, "check": check, "build": build, "expert": expert}[C["mode"]](sampler, seed)
    if r is None:
        return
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
    rows = [r for r in rows if r]
    keys = ("colors", "along", "offsets", "exact", "success", "correct", "attached", "grasps", "actions", "parse_fail", "gen_tokens")
    summary = {**C, "img": os.environ.get("LEGO_IMG"), "n": len(rows), "mean": {k: round(float(np.mean([r.get(k, 0) for r in rows])), 3) for k in keys if any(k in r for r in rows)}}
    good = [r for r in rows if "bad" not in r]
    if C["mode"] in ("step", "point", "locate", "target", "check"):
        summary["answered"] = len(good)
        summary["mean"] = {k: round(float(np.mean([r.get(k, 0) for r in rows])), 3) for k in ("color", "along", "offset", "near", "exact", "within_1cm", "within_snap", "yaw_within_10", "right", "named", "gen_tokens") if k in good[0]}
        summary["median_abs"] = {k: round(float(np.median([abs(r[k]) for r in good])), 2) for k in ("du", "dv", "dx", "dy", "err", "dyaw") if k in good[0]}
        summary["median_signed"] = {k: round(float(np.median([r[k] for r in good])), 2) for k in ("dx", "dy", "dyaw") if k in good[0]}
        if C["mode"] == "check":
            summary["said_correct"] = {k: [sum(r["said_correct"] for r in good if r["kind"] == k), sum(r["kind"] == k for r in good)] for k in PROBLEMS}
    if C["mode"] == "build":
        summary["correct_hist"] = [sum(r["correct"] == k for r in rows) for k in range(4)]
        summary["ends"] = {e: sum(r["end"] == e for r in rows) for e in {r["end"] for r in rows}}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary), flush=True)
    push()
    service.close("success")
