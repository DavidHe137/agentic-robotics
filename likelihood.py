"""How likely is a scripted Lift demo under untrained Inkling, in several text formats, with and without reasoning?

uv run likelihood.py demos demos 50                 save the images and states of 50 demos
uv run likelihood.py score demos out.jsonl 50       score every condition (continues an unfinished file)
"""
import concurrent.futures
import json
import re
import sys
from pathlib import Path

import numpy as np
import tinker
from PIL import Image
from tml_renderers import renderers
from tml_renderers.tinker import token_spans_to_tinker_model_input

from agent import EFFORT, IMAGE_SIZE, MAX_TOKENS, model, system_message, user_message
from env import Env, describe
from record import load_prompt

PARALLEL = 120
WRONG = 4
THOUGHTS = 8
SAMPLES = 32
ABOVE = 8
LIFT = 15
CUBE_HEIGHT = 2
CAMERA = np.array([50, 0, 55])
LOOK, UP = np.array([-1, 0, -1]) / 2**0.5, np.array([-1, 0, 1]) / 2**0.5
PIXELS = 500 / np.tan(np.radians(22.5))
NUMBER = r"(-?\d+(?:\.\d+)?)"


def pixel(x, y):
    """Where a point at the height of the cube's center is in the front image, from 0 to 1000."""
    ray = np.array([x, y, CUBE_HEIGHT]) - CAMERA
    return 500 + PIXELS * ray[1] / (ray @ LOOK), 500 - PIXELS * (ray @ UP) / (ray @ LOOK)


def unpixel(u, v):
    ray = LOOK + (u - 500) / PIXELS * np.array([0, 1, 0]) - (v - 500) / PIXELS * UP
    point = CAMERA + ray * (CUBE_HEIGHT - CAMERA[2]) / ray[2]
    return point[0], point[1]


def units_per_cm2(x, y):
    """Pixel cells in one square cm of table."""
    a, b, c = np.array(pixel(x, y)), np.array(pixel(x + 0.1, y)), np.array(pixel(x, y + 0.1))
    return abs(np.linalg.det(np.array([b - a, c - a]) / 0.1))


# Each format: the instruction, how each action starts, the action as text, the target x and y in a text, and the cells per square cm.
# An action is (tool before the move, target tool point, gripper), in cm.
def change_text(tool, target, gripper):
    dx, dy, dz = target - tool
    return f'{{"dx": {dx:.1f}, "dy": {dy:.1f}, "dz": {dz:.1f}, "gripper": "{gripper}"}}'


def target_text(tool, target, gripper):
    x, y, z = target
    return f'{{"x": {x:.1f}, "y": {y:.1f}, "z": {z:.1f}, "gripper": "{gripper}"}}'


def words_text(tool, target, gripper):
    dx, dy, dz = target - tool
    return (
        f"Move {abs(dx):.1f} cm {'toward' if dx > 0 else 'away from'} the front camera, {abs(dy):.1f} cm {'right' if dy > 0 else 'left'} "
        f"and {abs(dz):.1f} cm {'up' if dz > 0 else 'down'}, then {gripper} the gripper."
    )


def vector_text(tool, target, gripper):
    dx, dy, dz = (target - tool) / 100
    return f"action: {dx:.3f} {dy:.3f} {dz:.3f} 0 0 0 {1 if gripper == 'close' else -1}"


def pixel_text(tool, target, gripper):
    u, v = pixel(*target[:2])
    return f'{{"u": {u:.0f}, "v": {v:.0f}, "z": {target[2]:.1f}, "gripper": "{gripper}"}}'


def numbers(text, pattern):
    found = re.search(pattern, text)
    return found and [float(n) for n in found.groups()]


def read_change(text, tool):
    n = numbers(text, rf'"dx": {NUMBER}, "dy": {NUMBER}')
    return n and (tool[0] + n[0], tool[1] + n[1])


def read_target(text, tool):
    return numbers(text, rf'"x": {NUMBER}, "y": {NUMBER}')


def read_words(text, tool):
    found = re.search(rf"{NUMBER} cm (toward|away from) the front camera, {NUMBER} cm (right|left)", text)
    if found:
        dx, back, dy, side = found.groups()
        return tool[0] + float(dx) * (1 if back == "toward" else -1), tool[1] + float(dy) * (1 if side == "right" else -1)


def read_vector(text, tool):
    n = numbers(text, rf"action: {NUMBER} {NUMBER}")
    return n and (tool[0] + 100 * n[0], tool[1] + 100 * n[1])


def read_pixel(text, tool):
    n = numbers(text, rf'"u": {NUMBER}, "v": {NUMBER}')
    return n and unpixel(*n)


FORMATS = {
    "change": (
        'Reply with one JSON action on the last line: {"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}. The arm moves by (dx, dy, dz), then sets the gripper.',
        '{"dx":', change_text, read_change, lambda x, y: 100),
    "target": (
        'Reply with one JSON action on the last line: {"x": cm, "y": cm, "z": cm, "gripper": "open" or "close"}. The arm moves the tool point to (x, y, z), then sets the gripper.',
        '{"x":', target_text, read_target, lambda x, y: 100),
    "words": (
        'Reply with one action on the last line, in this form: "Move A cm toward (or away from) the front camera, B cm right (or left) and C cm up (or down), then open (or close) the gripper."',
        'Move', words_text, read_words, lambda x, y: 100),
    "vector": (
        "Reply with one action on the last line: action: dx dy dz droll dpitch dyaw gripper, in meters and radians, with gripper -1 for open and 1 for close. The arm moves by this change, then sets the gripper.",
        'action:', vector_text, read_vector, lambda x, y: 100),
    "pixel": (
        'Reply with one JSON action on the last line: {"u": pixel, "v": pixel, "z": cm, "gripper": "open" or "close"}. The arm moves the tool point over the place that appears at (u, v) in the front image, to height z, then sets the gripper. '
        "u runs from 0 (left edge) to 1000 (right edge) and v from 0 (top edge) to 1000 (bottom edge).",
        '{"u":', pixel_text, read_pixel, units_per_cm2),
}
CONDITIONS = [(facts, thinks) for facts in ["no facts", "facts"] for thinks in [False, True]] + [("cube position told", False)]


def save_demos(folder, count):
    for seed in range(count):
        out = folder / f"{seed:03d}"
        out.mkdir(parents=True, exist_ok=True)
        env = Env("Lift", seed)
        cube = 100 * (env.obs["cube_pos"] - env.origin)
        moves = []
        for number, (height, gripper) in enumerate([(CUBE_HEIGHT + ABOVE, "open"), (CUBE_HEIGHT, "close"), (CUBE_HEIGHT + LIFT, "close")], 1):
            for name, image in zip(["front", "wrist"], env.images(IMAGE_SIZE)):
                image.save(out / f"{number}_{name}.png")
            tool = 100 * env.tool()
            target = np.array([*cube[:2], height])
            moves.append({"observation": describe(env, number), "tool": tool.tolist(), "target": target.tolist(), "gripper": gripper})
            env.move((target - tool) / 100, 0)
            env.set_gripper(gripper)
        env.close()
        (out / "demo.json").write_text(json.dumps({"seed": seed, "cube": cube.tolist(), "success": env.success, "moves": moves}, indent=1))
        print(seed, env.success, flush=True)


RENDERER = renderers.Inkling2(EFFORT)
ANSWER = [RENDERER.tokenizer.encode_special(name) for name in ["message_model", "content_text"]]
END = [RENDERER.tokenizer.encode_special("end_message")]


def prompt(folder, demo, facts, style):
    """The conversation up to the first move."""
    lines = load_prompt("facts", "Lift").split("\n")
    if facts == "no facts":
        lines = [line for line in lines if not line.startswith(("The front camera is at", "The cube's center", "Before each move"))]
    system = "\n".join([*lines[:-1], FORMATS[style][0]])
    text = demo["moves"][0]["observation"]
    if facts == "cube position told":
        text += f" The center of the cube is at x={demo['cube'][0]:.1f} y={demo['cube'][1]:.1f} z={CUBE_HEIGHT:.1f} cm."
    images = [Image.open(folder / f"1_{name}.png") for name in ["front", "wrist"]]
    spans, _ = RENDERER.render_for_completion(system_message(system) + user_message(images, text))
    return token_spans_to_tinker_model_input(spans)


def extend(start, tokens):
    return tinker.ModelInput(chunks=[*start.chunks, tinker.EncodedTextChunk(tokens=tokens)])


def score(sampler, start, opening, text):
    """Log probability of an action text after its opening: of the part up to the end of y, and of the rest."""
    text = text.removeprefix(opening)
    tokens = RENDERER.tokenizer.encode_ordinary(text)
    logprobs = sampler.compute_logprobs(extend(start, tokens + END)).result(timeout=900)[-len(tokens) - 1:]
    end_of_y = [m.end() for m in re.finditer(NUMBER, text)][1]
    ends = np.cumsum([len(RENDERER.tokenizer.decode([token])) for token in tokens])
    split = int(np.searchsorted(ends, end_of_y)) + 2  # one token more: it shows that the number ended
    return sum(logprobs[:split]), sum(logprobs[split:])


def ask(sampler, start, count, max_tokens):
    params = tinker.SamplingParams(max_tokens=max_tokens, temperature=1.0, stop=RENDERER.stop())
    return [list(s.tokens) for s in sampler.sample(start, count, params).result(timeout=1800).sequences]


def run(sampler, folder, demos, seed, facts, thinks, style, thought):
    demo, move = demos[seed], demos[seed]["moves"][0]
    _, opening, write, read, cells = FORMATS[style]
    begin = ANSWER + RENDERER.tokenizer.encode_ordinary(opening)
    tool, target = np.array(move["tool"]), np.array(move["target"])
    start = prompt(folder / f"{seed:03d}", demo, facts, style)
    row = {"seed": seed, "facts": facts, "thinks": thinks, "format": style, "thought": thought, "truth": target[:2].tolist()}
    if thinks:
        [reply] = ask(sampler, start, 1, MAX_TOKENS)
        at = next((i for i in range(1, len(reply)) if reply[i:i + len(ANSWER)] == ANSWER), None)
        row["tokens"] = len(reply)
        if at is None:
            return {**row, "error": "no answer after the thinking"}
        row["thinking"], answers = RENDERER.tokenizer.decode(reply[:at]), [RENDERER.tokenizer.decode(reply[at + len(ANSWER):])]
        start = extend(start, reply[:at] + begin)
    else:
        start = extend(start, begin)
        answers = [opening + RENDERER.tokenizer.decode(t) for t in ask(sampler, start, SAMPLES, 100)]
    row["answers"], row["points"] = answers, [read(answer, tool) for answer in answers]
    row["cells"] = cells(*target[:2])
    others = [demos[(seed + 1 + i) % len(demos)]["cube"][:2] for i in range(WRONG)]
    places = [target] + [np.array([*xy, target[2]]) for xy in others]
    row["scores"] = [score(sampler, start, opening, write(tool, place, move["gripper"])) for place in places]
    row["direct"] = score(sampler, start, opening, write(tool, np.array([*target[:2], CUBE_HEIGHT]), "close"))  # skips the stop above the cube
    row["places"], row["text"] = [p[:2].tolist() for p in places], write(tool, target, move["gripper"])
    return row


def main():
    command, folder = sys.argv[1], Path(sys.argv[2])
    if command == "demos":
        return save_demos(folder, int(sys.argv[3]))
    out, count = Path(sys.argv[3]), int(sys.argv[4])
    demos = [json.loads((folder / f"{seed:03d}/demo.json").read_text()) for seed in range(len(list(folder.iterdir())))]
    done = [json.loads(line) for line in out.open()] if out.exists() else []
    done = {(r["seed"], r["facts"], r["thinks"], r["format"], r["thought"]) for r in done}
    jobs = [
        (seed, facts, thinks, style, thought)
        for seed in range(count) for facts, thinks in CONDITIONS for style in FORMATS for thought in range(THOUGHTS if thinks else 1)
    ]
    jobs = [job for job in jobs if job not in done]
    print(len(jobs), "to do", flush=True)
    sampler = model()
    with concurrent.futures.ThreadPoolExecutor(PARALLEL) as pool, out.open("a") as file:
        futures = [pool.submit(run, sampler, folder, demos, *job) for job in jobs]
        for number, future in enumerate(concurrent.futures.as_completed(futures), 1):
            if future.exception():
                print("failed", repr(future.exception())[:200], flush=True)
                continue
            print(json.dumps(future.result()), file=file, flush=True)
            if number % 100 == 0:
                print(number, flush=True)


if __name__ == "__main__":
    main()
