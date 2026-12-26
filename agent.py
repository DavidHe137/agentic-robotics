import base64
import functools
import io
import itertools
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
CONTEXT = 65536
WORKERS = 8
IMAGE_SIZE = 1024
JPEG_QUALITY = 95


@functools.cache
def model():
    return tinker.ServiceClient().create_sampling_client(base_model=MODEL).result()


def system_message(system):
    return MessageList.from_openai_chat_dicts([{"role": "system", "content": system}]).messages


def user_message(images, text):
    content = []
    for image in images:
        jpeg = io.BytesIO()
        image.save(jpeg, "JPEG", quality=JPEG_QUALITY)
        content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode()}})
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
        lines += [f"## {turn['observation']}", f"![]({number}_front.jpg) ![]({number}_wrist.jpg)", turn["thinking"]]
        lines.append(f"**{turn['answer'] or 'No answer'}**")
        if "error" in turn:
            lines.append(f"No valid action: {turn['error']}")
    return "\n\n".join(lines) + "\n"


def save(out, seed, system, turns, success):
    record = {"seed": seed, "success": success, "system": system, "turns": turns}
    (out / "episode.json").write_text(json.dumps(record, indent=1))
    (out / "transcript.md").write_text(transcript(record))


def episode(seed, system, out):
    out = out / f"{seed:03d}"
    out.mkdir(parents=True)
    renderer = renderers.Inkling2(EFFORT)
    params = tinker.SamplingParams(max_tokens=MAX_TOKENS, stop=renderer.stop())
    sampler = model()
    env = Lift(seed)
    messages = system_message(system)
    turns = []
    for number in itertools.count(1):
        images, observation = env.images(IMAGE_SIZE), describe(env, number)
        messages += user_message(images, observation)
        for name, image in zip(["front", "wrist"], images):
            image.save(out / f"{number}_{name}.jpg", quality=JPEG_QUALITY)

        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        if prompt.length + MAX_TOKENS > CONTEXT:
            break
        print(f"seed {seed}, action {number}: waiting for the model, context {prompt.length:,}/{CONTEXT:,} tokens", flush=True)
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
            print(f"seed {seed}, action {number}: no valid action after {len(reply):,} tokens in {turn['seconds']:.0f} s", flush=True)
            break
        print(f"seed {seed}, action {number}: {turn['answer'].strip().rpartition(chr(10))[2]} after {len(reply):,} tokens in {turn['seconds']:.0f} s", flush=True)
        save(out, seed, system, turns, env.success)
        messages += parsed
        env.move(delta)
        env.set_gripper(gripper)
        if env.success:
            break
    env.close()
    save(out, seed, system, turns, env.success)
    return {
        "seed": seed, "success": env.success, "turns": len(turns),
        "tokens": sum(turn["tokens"] for turn in turns), "seconds": round(sum(turn["seconds"] for turn in turns), 1),
    }


def main():
    prompt, out, episodes = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
    system = Path(__file__).with_name("prompts").joinpath(f"{prompt}.txt").read_text().strip()
    out.mkdir(parents=True)
    results = []
    with multiprocessing.Pool(min(WORKERS, episodes)) as pool, open(out / "results.jsonl", "w") as file:
        for result in pool.imap_unordered(functools.partial(episode, system=system, out=out), range(episodes)):
            results.append(result)
            print(json.dumps(result), file=file, flush=True)
            print(result, flush=True)
    successes = sum(r["success"] for r in results)
    print(f"{successes}/{episodes} lifted, {sum(r['tokens'] for r in results) / episodes:.0f} tokens per episode")


if __name__ == "__main__":
    main()
