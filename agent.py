import base64
import functools
import io
import json
import multiprocessing
import sys
import time
from pathlib import Path

import numpy as np
import tinker
from tml_renderers import renderers
from tml_renderers.chat import MessageList, Text, Thinking
from tml_renderers.tinker import token_spans_to_tinker_model_input

from env import GRIPPER, Lift

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.5
MAX_TOKENS = 8192
MAX_ACTIONS = 8
WORKERS = 8
IMAGE_SIZE = 1024

SYSTEM = f"""You control a Franka robot arm with a parallel gripper. Task: pick up the red cube and lift it.
Each turn you see two camera images (first the front camera, then the wrist camera) and the gripper's tool point in cm, where z is the height above the table.
Axes: +x points toward the front camera (down in the front image), +y points to the right in the front image, +z points up.
The front camera is at x=50.0 y=0.0 z=55.0 cm, looks along the direction (-0.71, 0.00, -0.71) and has a 45 degree field of view.
The cube's center is 2 cm above the table while it rests there; to grasp it, the tool point must be at that height when the gripper closes.
Before each move, compute the x and y of the cube's center from where it appears in the front image and the camera pose above.
Reply with one JSON action on the last line: {{"dx": cm, "dy": cm, "dz": cm, "gripper": "open" or "close"}}. The arm moves by (dx, dy, dz), then sets the gripper.
The episode ends when the task is done, or after {MAX_ACTIONS} actions."""


@functools.cache
def model():
    return tinker.ServiceClient().create_sampling_client(base_model=MODEL).result()


def system_message():
    return MessageList.from_openai_chat_dicts([{"role": "system", "content": SYSTEM}]).messages


def user_message(images, text):
    content = []
    for image in images:
        png = io.BytesIO()
        image.save(png, "PNG")
        content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode()}})
    content.append({"type": "text", "text": text})
    return MessageList.from_openai_chat_dicts([{"role": "user", "content": content}]).messages


def describe(env, turn):
    x, y, z = 100 * env.tool()
    gripper = {"open": "open", "close": "closed"}[env.gripper]
    return f"Action {turn}. Tool point: x={x:.1f} y={y:.1f} z={z:.1f} cm. Gripper {gripper}, width {100 * env.gripper_width():.1f} cm."


def parse_action(text):
    action = json.loads(text.strip().rpartition("\n")[2])
    if action["gripper"] not in GRIPPER:
        raise ValueError(action["gripper"])
    return np.array([action["dx"], action["dy"], action["dz"]], dtype=float) / 100, action["gripper"]


def transcript(record):
    lines = [record["system"]]
    for number, turn in enumerate(record["turns"], 1):
        lines += [f"## {turn['observation']}", f"![]({number}_front.png) ![]({number}_wrist.png)", turn["thinking"]]
        lines.append(f"**{turn['answer'] or 'No answer'}**")
        if "error" in turn:
            lines.append(f"No valid action: {turn['error']}")
    return "\n\n".join(lines) + "\n"


def episode(seed, out):
    out = out / f"{seed:03d}"
    out.mkdir(parents=True)
    renderer = renderers.Inkling2(EFFORT)
    params = tinker.SamplingParams(max_tokens=MAX_TOKENS, stop=renderer.stop())
    sampler = model()
    env = Lift(seed)
    messages = system_message()
    turns = []
    for number in range(1, MAX_ACTIONS + 1):
        images, observation = env.images(IMAGE_SIZE), describe(env, number)
        messages += user_message(images, observation)
        for name, image in zip(["front", "wrist"], images):
            image.save(out / f"{number}_{name}.png")

        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        start = time.time()
        reply = sampler.sample(prompt, 1, params).result().sequences[0].tokens
        turn = {
            "observation": observation, "thinking": renderer.tokenizer.decode(reply), "answer": "",
            "tokens": len(reply), "seconds": time.time() - start,
        }
        turns.append(turn)
        try:
            parsed = list(parser.parse_tokens(reply))
            turn["thinking"] = "".join(m.content.text for m in parsed if isinstance(m.content, Thinking))
            turn["answer"] = "".join(m.content.text for m in parsed if isinstance(m.content, Text))
            delta, gripper = parse_action(turn["answer"])
        except (ValueError, KeyError, TypeError) as error:
            turn["error"] = repr(error)
            break
        messages += parsed
        env.move(delta)
        env.set_gripper(gripper)
        if env.success:
            break
    env.close()
    record = {"seed": seed, "success": env.success, "system": SYSTEM, "turns": turns}
    (out / "episode.json").write_text(json.dumps(record, indent=1))
    (out / "transcript.md").write_text(transcript(record))
    return {
        "seed": seed, "success": env.success, "turns": len(turns),
        "tokens": sum(turn["tokens"] for turn in turns), "seconds": round(sum(turn["seconds"] for turn in turns), 1),
    }


def main():
    out, episodes = Path(sys.argv[1]), int(sys.argv[2])
    out.mkdir(parents=True)
    results = []
    with multiprocessing.Pool(min(WORKERS, episodes)) as pool, open(out / "results.jsonl", "w") as file:
        for result in pool.imap_unordered(functools.partial(episode, out=out), range(episodes)):
            results.append(result)
            print(json.dumps(result), file=file, flush=True)
            print(result, flush=True)
    successes = sum(r["success"] for r in results)
    print(f"{successes}/{episodes} lifted, {sum(r['tokens'] for r in results) / episodes:.0f} tokens per episode")


if __name__ == "__main__":
    main()
