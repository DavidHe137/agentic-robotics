import concurrent.futures as cf
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

from scenes import FRONT, WRIST, Scene

C = {"seeds": "10000:10025", "size": 1024, "effort": 0.5, "temperature": 1.0, "max_tokens": 8192, "parallel": 100,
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

    while True:
        target = free_pose(s, rng)
        d = np.round((target - tool) * 100, 1)
        flip = np.array([-d[0], -d[1], d[2]])
        if 6 < np.linalg.norm(d[:2]) < 20 and np.all(np.abs((tool + flip / 100)[:2]) < 0.22) and in_frame(s, target) and in_frame(s, tool + flip / 100):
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


BUILD = {"round1": round1}
TASKS = {"round1": ["Lift", "Stack"]}


def parse(text):
    for m in reversed(re.findall(r"\{[^{}]*\}", text)):
        try:
            return json.loads(m)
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
            rows.append({k: v for k, v in x.items() if k != "images"} | {"pred": parse(text) or parse(think[-400:]), "answer": text[-300:], "thinking": think[-3000:],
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
