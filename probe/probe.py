import concurrent.futures as cf
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import robosuite.utils.transform_utils as T

from scenes import FRONT, WRIST, Scene

C = {"seeds": "10000:10025", "size": 1024, "effort": 0.5, "temperature": 1.0, "max_tokens": 16384, "parallel": 100,
     "samples": 1, "only": "", "model": "thinkingmachines/Inkling-2-Mini:peft:65536:free", "round": "round1"}
SYSTEM = """You see a Franka robot arm with a parallel gripper at a table.
The front camera faces the robot. The tool point is the point midway between the two fingertips, and z is the height above the table.
Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up.
Think briefly, then answer the question with one JSON object on the last line."""
PX = 'Answer {"u": .., "v": ..}, where u runs from 0 (left edge) to 1000 (right edge) and v from 0 (top edge) to 1000 (bottom edge).'
VIEWS = "Images: the front camera, then the wrist camera. "
STEPS = {"above": "move the open gripper to a spot above the cube", "down": "lower the open gripper around the cube",
         "close": "close the gripper", "lift": "lift the gripper", "open": "open the gripper to try again"}


def item(probe, images, text, truth, **meta):
    return {"probe": probe, "images": images, "text": text, "truth": truth, "meta": meta}


def free_pose(s, rng, lo=0.06, hi=0.28):
    return np.array([*rng.uniform(-0.18, 0.18, 2), s.lift.table_z() + rng.uniform(lo, hi)])


def in_frame(s, p):
    return all(60 < v < 940 for v in s.pixel(p))


def camera_text(s, shift=(0, 0, 0), tilt=0.0):
    sim = s.lift.env.sim
    cam = sim.model.camera_name2id(FRONT)
    look = -sim.data.cam_xmat[cam].reshape(3, 3)[:, 2]
    a = np.arctan2(look[2], np.hypot(look[0], look[1])) + np.radians(tilt)
    look = np.array([*(look[:2] / np.hypot(*look[:2]) * np.cos(a)), np.sin(a)])
    p = s.cm(sim.data.cam_xpos[cam] + np.array(shift) / 100)
    return f" The front camera is at x={p[0]} y={p[1]} z={p[2]} cm, looks along the direction ({look[0]:.2f}, {look[1]:.2f}, {look[2]:.2f}) and has a {sim.model.cam_fovy[cam]:.0f} degree field of view."


def aim_camera(s, pos, target):
    sim = s.lift.env.sim
    cam = sim.model.camera_name2id(FRONT)
    z = (pos - target) / np.linalg.norm(pos - target)
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    sim.model.cam_pos[cam] = pos
    sim.model.cam_quat[cam] = T.convert_quat(T.mat2quat(np.stack([x, np.cross(z, x), z], axis=1)), to="wxyz")
    sim.forward()


def fmt(d):
    return "(" + ", ".join(f"d{k}={v:+.1f}" for k, v in zip("xyz", d)) + ") cm"


def round1(seed, scenes, size):
    rng = np.random.default_rng([seed, 1])
    s = scenes["Lift"]
    s.reset(seed)
    out = []
    while True:
        s.go(free_pose(s, rng), "open")
        if s.mask().sum() >= 60 and in_frame(s, s.tool):
            break
    front, wrist = s.image(FRONT, size), s.image(WRIST, size)
    st, tool, cube = s.state(), s.tool, s.pos()
    rel = np.round((cube - tool) * 100, 1).tolist()
    m = {"tool": s.cm(tool), "cube": s.cm(cube)}
    out.append(item("point_cube", [front], f"Point to the center of the red cube in the front image. {PX}", s.pixel(cube), box=s.box(s.mask()), **m))
    out.append(item("point_tool", [front], f"Point to the tool point (midway between the two fingertips) in the front image. {PX}", s.pixel(tool), **m))
    out.append(item("wrist_visible", [wrist], 'This is the wrist camera image. Is any part of the red cube visible in it? Answer {"answer": "yes" or "no"}.',
                    "yes" if s.mask(cam=WRIST).sum() > 20 else "no", **m))
    out.append(item("side", [front, wrist], VIEWS + "Compare the red cube with the spot on the table straight below the tool point. "
                    'Is the cube to the left or right of that spot (y axis), and is it nearer to or farther from the front camera (x axis)? '
                    'Answer {"y": "left" or "right", "x": "nearer" or "farther"}.',
                    {"y": "right" if rel[1] > 0 else "left", "x": "nearer" if rel[0] > 0 else "farther"}, rel=rel, **m))
    out.append(item("where_cm", [front, wrist], VIEWS + st + ' Where is the center of the red cube relative to the tool point? Answer {"dx": cm, "dy": cm, "dz": cm}.', rel, **m))
    goal = np.round((cube + [0, 0, 0.08] - tool) * 100, 1).tolist()
    ask = 'Give the one move (dx, dy, dz) that puts the tool point 8 cm straight above the center of the red cube. Answer {"dx": cm, "dy": cm, "dz": cm}.'
    out.append(item("move_above", [front, wrist], VIEWS + st + " " + ask, goal, **m))
    c = m["cube"]
    out.append(item("move_above_told", [front, wrist], VIEWS + st + f" The center of the red cube is at x={c[0]} y={c[1]} z={c[2]} cm. " + ask, goal, **m))

    for k in range(100000):
        target = free_pose(s, rng)
        d = np.round((target - tool) * 100, 1)
        flip = np.array([-d[0] if k < 5000 else d[0], -d[1], d[2]])
        if (k < 5000 or abs(d[1]) > 3) and 6 < np.linalg.norm(d[:2]) < 20 and np.all(np.abs((tool + flip / 100)[:2]) < 0.22) and in_frame(s, target) and in_frame(s, tool + flip / 100):
            break
    s.go(tool + d / 100, "open")
    after, moved = s.image(FRONT, size), np.round((s.tool - tool) * 100, 1).tolist()
    px = s.pixel(s.tool)
    now = f"Front camera image. {st} The arm now moves by {fmt(d)}. "
    out.append(item("next_pixel", [front], now + f"Where in this image will the tool point be after the move? {PX}", px, before=s.pixel(tool), move=moved, **m))
    out.append(item("next_state", [front], now + 'What will the tool point be after the move? Answer {"x": cm, "y": cm, "z": cm}.', s.cm(s.tool), **m))
    s.go(tool + flip / 100, "open")
    wrong = s.image(FRONT, size)
    right = "AB"[rng.integers(2)]
    pair = [after, wrong] if right == "A" else [wrong, after]
    out.append(item("next_image", [front, *pair], f"Image 1 is the front camera now. {st} The arm moves by {fmt(d)}. "
                    'Image 2 is option A and image 3 is option B. Which one shows the scene after the move? Answer {"answer": "A" or "B"}.', right, move=moved, **m))
    out.append(item("which_move", [front, after], "Two front camera images, before and after one straight arm move. By how much did the tool point move? "
                    'Answer {"dx": cm, "dy": cm, "dz": cm}.', moved, **m))

    phase = ["above", "down", "close", "lift", "open"][seed % 5]
    side = np.array([rng.choice([-1, 1]) * rng.uniform(0.05, 0.07), 0, 0]) if rng.random() < 0.5 else np.array([0, rng.choice([-1, 1]) * rng.uniform(0.085, 0.10), 0])
    s.reset(seed)
    if phase == "above":
        s.go(tool, "open")
    else:
        s.go(cube + [0, 0, 0.08], "open")
        if phase in ("close", "lift"):
            s.go(s.pos(), "open")
        if phase == "lift":
            s.act([0, 0, 0], "close")
        if phase == "open":
            s.go(cube + side + [0, 0, 0.08], "open")
            s.go(cube + side, "open")
            s.act([0, 0, 0], "close")
    opts = list(STEPS)
    rng.shuffle(opts)
    out.append(item("next_step", [s.image(FRONT, size), s.image(WRIST, size)], VIEWS + s.state() + " Task: pick up the red cube and lift it. What should the robot do next?\n" +
                    "\n".join(f"{'ABCDE'[i]}. {STEPS[o]}" for i, o in enumerate(opts)) + '\nAnswer {"answer": letter}.',
                    "ABCDE"[opts.index(phase)], phase=phase, opts=opts, held=bool(s.lift.held())))

    hold = bool(rng.integers(2))
    s.reset(seed)
    off = np.zeros(3) if hold else side
    s.go(cube + off + [0, 0, 0.08], "open")
    s.go(cube + off, "open")
    s.act([0, 0, 0], "close")
    for name, lift in (("grasped", 0), ("grasped_lifted", 6)):
        if lift:
            s.act([0, 0, lift], "close")
        held = "yes" if s.lift.held() else "no"
        im = [s.image(FRONT, size), s.image(WRIST, size)]
        q = 'The gripper has just closed. Is it holding the red cube between its fingers? Answer {"answer": "yes" or "no"}.'
        out.append(item(name, im, VIEWS + q, held, planned=hold))
        if not lift:
            out.append(item("grasped_width", im, VIEWS + s.state() + " " + q, held, planned=hold))

    s = scenes["Stack"]
    s.reset(seed)
    a, b = s.pos("cubeA"), s.pos("cubeB")
    phrases = {"the red cube": "cubeA", "the green cube": "cubeB", "the smaller cube": "cubeA", "the cube farther to the left in the image": "cubeA" if s.pixel(a)[0] < s.pixel(b)[0] else "cubeB",
               "the cube nearer to the front camera": "cubeA" if a[0] > b[0] else "cubeB"}
    ph = list(phrases)[seed % len(phrases)]
    name = phrases[ph]
    other = "cubeB" if name == "cubeA" else "cubeA"
    out.append(item("refer", [s.image(FRONT, size)], f"Point to the center of {ph} in the front image. {PX}", s.pixel(s.pos(name)),
                    box=s.box(s.mask(name)), other=s.box(s.mask(other)), phrase=ph))
    return out


def round2(seed, scenes, size):
    rng = np.random.default_rng([seed, 1])
    s = scenes["Lift"]
    s.reset(seed)
    tz = s.lift.table_z()
    out = []
    while True:
        s.go(free_pose(s, rng), "open")
        if s.mask().sum() >= 60 and in_frame(s, s.tool):
            break
    tool, cube = s.tool, s.pos()
    m = {"tool": s.cm(tool), "cube": s.cm(cube)}
    rel = np.round((cube - tool) * 100, 1).tolist()
    q = ' Where is the center of the red cube relative to the tool point? Answer {"dx": cm, "dy": cm, "dz": cm}.'
    marks = [(0, 0), (-20, -20), (-20, 20), (20, -20), (20, 20)]
    calib = " Calibration, for points on the table surface (z=0): " + ", ".join(
        "x={} y={} cm is at u={:.0f} v={:.0f}".format(x, y, *s.pixel(np.array([x / 100, y / 100, tz]))) for x, y in marks) + \
        ". u runs from 0 (left edge) to 1000 (right edge) and v from 0 (top edge) to 1000 (bottom edge) of the front image."
    camera = camera_text(s)
    front, wrist, st = s.image(FRONT, size), s.image(WRIST, size), s.state()
    out.append(item("where_calib", [front, wrist], VIEWS + st + calib + q, rel, **m))
    out.append(item("where_camera", [front, wrist], VIEWS + st + camera + q, rel, **m))
    out.append(item("where_nostate", [front, wrist], VIEWS + q.strip(), rel, **m))
    out.append(item("spot_below", [front], f"{st} Point to the spot on the table straight below the tool point in the front image. {PX}", s.pixel(np.array([tool[0], tool[1], tz])), before=s.pixel(tool), **m))
    abs_q = ' Where is the center of the red cube? Answer {"x": cm, "y": cm, "z": cm}.'
    out.append(item("cube_abs", [front], "Front camera image. " + st + abs_q, s.cm(cube), **m))
    out.append(item("cube_abs_calib", [front], "Front camera image. " + st + calib + abs_q, s.cm(cube), **m))
    if s.mask(cam="birdview").sum() >= 30:
        top = "Images: a camera looking straight down at the table (+x points {}, +y points {} in it), then the wrist camera. "
        a, b = (np.array(s.pixel(np.array(v), "birdview")) - s.pixel(np.array([0, 0, tz]), "birdview") for v in ([0.1, 0, tz], [0, 0.1, tz]))
        way = lambda v: ("right" if v[0] > 0 else "left") if abs(v[0]) > abs(v[1]) else ("down" if v[1] > 0 else "up")
        out.append(item("where_top", [s.image("birdview", size), wrist], top.format(way(a), way(b)) + st + q, rel, **m))

    for _ in range(50):
        p = np.array([*rng.uniform(-0.18, 0.18, 2), tz + 0.03])
        if np.linalg.norm((p - cube)[:2]) < 0.10:
            continue
        s.go(np.array([p[0], p[1], tz + 0.2]), "open")
        s.go(p, "open")
        if s.mask().sum() >= 60:
            break
    out.append(item("where_low", [s.image(FRONT, size), s.image(WRIST, size)], VIEWS + s.state() + q, np.round((s.pos() - s.tool) * 100, 1).tolist(), tool=s.cm(s.tool), cube=s.cm(s.pos())))

    s.reset(seed)
    s.go(np.array([*rng.uniform(-0.1, 0.1, 2), tz + rng.uniform(0.1, 0.2)]), "open")
    before = s.image(FRONT, size)
    ways = {"toward the front camera": (1, 0, 0), "away from the front camera": (-1, 0, 0), "left in the image": (0, -1, 0), "right in the image": (0, 1, 0), "straight up": (0, 0, 1), "straight down": (0, 0, -1)}
    w = list(ways)[seed % 6]
    s.act(np.array(ways[w]) * 7.0, "open")
    out.append(item("move_direction", [before, s.image(FRONT, size)], "Two front camera images, before and after the gripper made one straight 7 cm move. Which way did it move? Options: " +
                    "; ".join(f"{'ABCDEF'[i]}. {k}" for i, k in enumerate(ways)) + '. Answer {"answer": letter}.', "ABCDEF"[seed % 6], phase=w))

    s.reset(seed)
    k = seed % 5
    names = ["centered above the cube", "needs to move toward the front camera", "needs to move away from the front camera", "needs to move left (in the front image)", "needs to move right (in the front image)"]
    off = np.array([(0, 0, 0), (-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0)][k]) * rng.uniform(0.025, 0.04)
    s.go(s.pos() + off + [0, 0, 0.08], "open")
    out.append(item("center", [s.image(FRONT, size), s.image(WRIST, size)], VIEWS + "The gripper is about 8 cm above the red cube and will go straight down to grasp it. Is it centered, or which way must it move first?\n" +
                    "\n".join(f"{'ABCDE'[i]}. {n}" for i, n in enumerate(names)) + '\nAnswer {"answer": letter}.', "ABCDE"[k], phase=names[k], off=float(np.abs(off).max() * 100)))

    s.reset(seed)
    close, near = bool(rng.integers(2)), bool(rng.integers(2))
    s.go(cube + [0, 0, 0.08] if near else tool, "open")
    if close:
        s.act([0, 0, 0], "close")
    im = [s.image(FRONT, size), s.image(WRIST, size)]
    out.append(item("gripper_open", im, VIEWS + 'Are the gripper fingers open or closed? Answer {"answer": "open" or "closed"}.', "closed" if close else "open", near=near))
    return out


def judge(seed, scenes, size):
    case = json.loads((Path(__file__).parent / "cases.jsonl").read_text().splitlines()[seed])
    s = scenes["Lift"]
    s.reset(case["seed"])
    views = lambda: [s.image(FRONT, size), s.image(WRIST, size)]
    first = views()
    frames, lines, trace = [], [f"Start. {s.state()}"], []
    for k, a in enumerate(case["actions"]):
        s.lift.step(a)
        frames.append(views())
        lines.append(f"After action {k + 1} {json.dumps(a)}. {s.state()}")
        trace.append({"state": s.lift.state(), "cube": s.cm(s.pos()), "held": bool(s.lift.held())})
    truth = "yes" if case["success"] else "no"
    meta = {"run": case["run"], "seed_env": case["seed"], "cause": case["cause"], "first_close_offset": case["first_close_offset"], "trace": trace, "actions": case["actions"]}
    task = "Task: pick up the red cube and lift it off the table. "
    ask = 'Did the robot succeed? Answer {"answer": "yes" or "no"}.'
    out = [item("judge_final", frames[-1], VIEWS + task + "These are the last frames of the episode. " + ask, truth, **meta),
           item("judge_final_state", frames[-1], VIEWS + task + "These are the last frames of the episode. " + s.state() + " " + ask, truth, **meta),
           item("judge_first_final", first + frames[-1], task + "Images 1 and 2 are the front and wrist cameras at the start, images 3 and 4 at the end of the episode. " + ask, truth, **meta)]
    if not case["success"]:
        every = first + [im for f in frames for im in f]
        opts = {"missed": "the gripper closed without the cube between its fingers and never held it", "dropped": "the gripper held the cube at some point but lost it", "not_lifted": "the gripper holds the cube at the end but has not lifted it",
                "never_closed": "the gripper never closed"}
        order = [list(opts)[i] for i in np.random.default_rng(seed).permutation(4)]
        text = task + "The robot failed. The images are the front and wrist cameras at the start and after every action.\n" + "\n".join(lines) + "\nWhat went wrong?\n" + \
            "\n".join(f"{'ABCD'[i]}. {t}" for i, t in enumerate(opts[o] for o in order)) + '\nAnswer {"answer": letter, "why": "one sentence"}.'
        out.append(item("diagnose", every, text, "ABCD"[order.index(case["cause"])], phase=case["cause"], opts=order, **meta))
        o = case["first_close_offset"]
        if case["cause"] == "missed" and max(abs(o[0]), abs(o[1])) > 2:
            out.append(item("diagnose_offset", every, task + "The robot failed: it closed the gripper beside the cube. The images are the front and wrist cameras at the start and after every action.\n" + "\n".join(lines) +
                            '\nAt the moment the gripper first closed, where was the center of the red cube relative to the tool point? Answer {"dx": cm, "dy": cm, "dz": cm}.', [-v for v in o], **meta))
    return out


def round3(seed, scenes, size):
    rng = np.random.default_rng([seed, 1])
    s = scenes["Lift"]
    s.reset(seed)
    sim = s.lift.env.sim
    cam = sim.model.camera_name2id(FRONT)
    home = sim.model.cam_pos[cam].copy(), sim.model.cam_quat[cam].copy()
    while True:
        s.go(free_pose(s, rng), "open")
        if s.mask().sum() >= 60 and in_frame(s, s.tool):
            break
    tool, cube = s.tool, s.pos()
    m = {"tool": s.cm(tool), "cube": s.cm(cube)}
    rel = np.round((cube - tool) * 100, 1).tolist()
    q = ' Where is the center of the red cube relative to the tool point? Answer {"dx": cm, "dy": cm, "dz": cm}.'
    views, st = [s.image(FRONT, size), s.image(WRIST, size)], s.state()
    out = [item("where_camera", views, VIEWS + st + camera_text(s) + q, rel, **m),
           item("where_camera_wrong", views, VIEWS + st + camera_text(s, tilt=20) + q, rel, **m),
           item("where_camera_nostate", views, VIEWS + camera_text(s).strip() + q, rel, **m),
           item("where_camera_front", views[:1], "Front camera image. " + st + camera_text(s) + q, rel, **m)]
    center = np.array([0, 0, s.lift.table_z()])
    for _ in range(200):
        aim_camera(s, center + [rng.uniform(0.45, 0.7), rng.uniform(-0.25, 0.25), rng.uniform(0.45, 0.8)], center + [*rng.uniform(-0.08, 0.08, 2), 0.05])
        if s.mask().sum() >= 60 and in_frame(s, tool):
            break
    moved = [s.image(FRONT, size), views[1]]
    note = " The images are from a camera that may be turned, so image directions need not line up with x and y."
    out.append(item("where_moved_blind", moved, VIEWS + st + note + q, rel, cam=camera_text(s), **m))
    out.append(item("where_moved_camera", moved, VIEWS + st + note + camera_text(s) + q, rel, cam=camera_text(s), **m))
    sim.model.cam_pos[cam], sim.model.cam_quat[cam] = home
    sim.forward()
    return out


BUILD = {"round3": round3, "round1": round1, "round2": round2, "judge": judge}
TASKS = {"round3": ["Lift"], "round1": ["Lift", "Stack"], "round2": ["Lift"], "judge": ["Lift"]}


def parse(text):
    for m in reversed(re.findall(r"\{[^{}]*\}", text)):
        try:
            return json.loads(re.sub(r"\+?(-?[\d.]+) *cm", r"\1", m))
        except ValueError:
            continue
    return None


def main():
    import tinker
    from tinker_cookbook import renderers, tokenizer_utils
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(C))
    renderer = renderers.get_renderer("tml_v0", tokenizer_utils.get_tokenizer("thinkingmachines/Inkling-2-Mini"))
    service = tinker.ServiceClient()
    sampler = service.create_sampling_client(base_model=C["model"])
    params = tinker.SamplingParams(max_tokens=C["max_tokens"], temperature=C["temperature"], stop=renderer.get_stop_sequences())

    def ask(x):
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": [{"type": "image", "image": im} for im in x["images"]] + [{"type": "text", "text": x["text"]}]}]
        prompt = renderer.build_generation_prompt(msgs, effort=C["effort"])
        for attempt in range(6):
            try:
                seqs = sampler.sample(prompt, C["samples"], params).result(timeout=600).sequences
                break
            except Exception as exc:
                print("sample error", repr(exc)[:200], flush=True)
                time.sleep(2 ** attempt)
        else:
            return []
        rows = []
        for seq in seqs:
            content = renderer.parse_response(list(seq.tokens))[0]["content"]
            parts = [{"type": "text", "text": content}] if isinstance(content, str) else content
            text = "".join(c.get("text", "") for c in parts if c.get("type") == "text")
            think = "".join(c.get("thinking", "") for c in parts if c.get("type") == "thinking")
            rows.append({k: v for k, v in x.items() if k != "images"} | {"pred": parse(text) or parse(think[-400:]), "answer": text[-300:], "thinking": think[-3000:], "effort": C["effort"],
                                                                         "gen_tokens": len(seq.tokens), "prompt_tokens": prompt.length, "size": C["size"]})
        return rows

    with cf.ThreadPoolExecutor(C["parallel"]) as pool:
        futures = [pool.submit(ask, x) for x in items()]
        with open(out / "answers.jsonl", "a") as f:
            for fut in futures:
                for row in fut.result():
                    f.write(json.dumps(row) + "\n")
    service.close("success")


def items():
    scenes = {t: Scene(t) for t in TASKS[C["round"]]}
    a, b = map(int, C["seeds"].split(":"))
    for seed in range(a, b):
        for x in BUILD[C["round"]](seed, scenes, C["size"]):
            if not C["only"] or x["probe"] in C["only"].split(","):
                yield x | {"seed": seed}


if __name__ == "__main__":
    C.update({k: type(C[k])(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])})
    main()
