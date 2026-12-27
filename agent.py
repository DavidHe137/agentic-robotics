import argparse
import base64
import functools
import io
import itertools
import json
import multiprocessing
import threading
import time
from pathlib import Path

import tinker
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Column
from tml_renderers import renderers
from tml_renderers.chat import MessageList, Text, Thinking
from tml_renderers.tinker import token_spans_to_tinker_model_input

from env import TASKS, Env, describe, parse_action
from record import describe_run, load_prompt, save
from replay import replay

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.5
TEMPERATURE = 1.0
MAX_TOKENS = 8192
CONTEXT = 65536
WORKERS = 8
IMAGE_SIZE = 1024
JPEG_QUALITY = 95
ANSWER_START = '{"dx":'
MAX_ANSWER_TOKENS = 200
SETTINGS = {"model": MODEL, "effort": EFFORT, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "context": CONTEXT}


@functools.cache
def model(checkpoint):
    source = {"model_path": checkpoint} if checkpoint else {"base_model": MODEL}
    return tinker.ServiceClient().create_sampling_client(**source).result()


def answer_frame(tokenizer):
    """Return the tokens that come before and after the generated part of a reply without thinking."""
    start = [tokenizer.encode_special(name) for name in ["message_model", "content_text"]] + tokenizer.encode_ordinary(ANSWER_START)
    return start, [tokenizer.encode_special(name) for name in ["end_message", "content_model_end_sampling"]]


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


def sample(sampler, renderer, prompt, think):
    """Return the tokens of one reply. Without thinking, the reply starts inside the JSON action and stops at its end."""
    if think:
        params = tinker.SamplingParams(max_tokens=MAX_TOKENS, temperature=TEMPERATURE, stop=renderer.stop())
        return sampler.sample(prompt, 1, params).result().sequences[0].tokens
    start, end = answer_frame(renderer.tokenizer)
    params = tinker.SamplingParams(max_tokens=MAX_ANSWER_TOKENS, temperature=TEMPERATURE, stop=end[:1])
    prompt = prompt.append(tinker.EncodedTextChunk(tokens=start))
    tokens = sampler.sample(prompt, 1, params).result().sequences[0].tokens
    return start + list(itertools.takewhile(lambda token: token != end[0], tokens)) + end


def episode(seed, task, system, out, status, effort, think, checkpoint):
    out = out / f"{seed:03d}"
    out.mkdir(parents=True)
    status.put((seed, "starting", 0, ""))
    renderer = renderers.Inkling2(effort)
    sampler = model(checkpoint)
    env = Env(task, seed)
    messages = system_message(system)
    turns = []
    action = ""
    for number in itertools.count(1):
        images, observation = env.images(IMAGE_SIZE), describe(env, number)
        messages += user_message(images, observation)
        for name, image in zip(["front", "wrist"], images):
            image.save(out / f"{number}_{name}.jpg", quality=JPEG_QUALITY)

        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        if prompt.length + MAX_TOKENS > CONTEXT:
            break
        status.put((seed, f"action {number} thinking", prompt.length, action))
        start = time.time()
        reply = sample(sampler, renderer, prompt, think == "always" or think == "first" and number == 1)
        turn = {
            "observation": observation, "thinking": renderer.tokenizer.decode(reply), "answer": "",
            "tokens": len(reply), "seconds": time.time() - start,
        }
        turns.append(turn)
        try:
            parsed = list(parser.parse_tokens(reply))
            turn["thinking"] = "".join(m.content.text for m in parsed if isinstance(m.content, Thinking))
            turn["answer"] = "".join(m.content.text for m in parsed if isinstance(m.content, Text))
            delta, spin, gripper = parse_action(turn["answer"])
        except (ValueError, KeyError, TypeError) as error:
            turn["error"] = repr(error)
            break
        action = turn["answer"].strip().rpartition("\n")[2]
        status.put((seed, f"action {number} moving", prompt.length, action))
        save(out, task, seed, system, turns, env.success)
        messages += parsed
        env.move(delta, spin)
        env.set_gripper(gripper)
        if env.success:
            break
    env.close()
    save(out, task, seed, system, turns, env.success)
    status.put((seed, None, 0, ""))
    return {
        "seed": seed, "success": env.success, "turns": len(turns),
        "tokens": sum(turn["tokens"] for turn in turns), "seconds": round(sum(turn["seconds"] for turn in turns), 1),
    }


def show(status, progress):
    rows = {}
    for seed, stage, context, action in iter(status.get, None):
        if stage is None:
            progress.remove_task(rows.pop(seed))
            continue
        if seed not in rows:
            rows[seed] = progress.add_task("", total=CONTEXT, info="")
        progress.reset(rows[seed], completed=context, description=f"seed {seed}: {stage}", info=f"{context:,} tokens  {action}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("out", type=Path)
    parser.add_argument("episodes", type=int)
    parser.add_argument("--task", default="Lift", choices=TASKS)
    parser.add_argument("--first-seed", type=int, default=0)
    parser.add_argument("--checkpoint")
    parser.add_argument("--effort", type=float, default=EFFORT)
    parser.add_argument("--think", default="always", choices=["always", "first", "never"])
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    prompt, out, episodes = args.prompt, args.out, args.episodes
    system = load_prompt(prompt, args.task)
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps(describe_run(SETTINGS | {"effort": args.effort, "think": args.think, "checkpoint": args.checkpoint}), indent=1))
    results = []
    info = TextColumn("{task.fields[info]}", markup=False, table_column=Column(ratio=1, no_wrap=True))
    progress = Progress(TextColumn("{task.description}"), BarColumn(20), TimeElapsedColumn(), info, expand=True)
    with (
        multiprocessing.Manager() as manager, multiprocessing.Pool(min(WORKERS, episodes)) as pool,
        open(out / "results.jsonl", "w") as file, progress,
    ):
        status = manager.Queue()
        display = threading.Thread(target=show, args=(status, progress), daemon=True)
        display.start()
        total = progress.add_task(prompt, total=episodes, info=f"0 of {episodes} done")
        run = functools.partial(
            episode, task=args.task, system=system, out=out, status=status, effort=args.effort, think=args.think, checkpoint=args.checkpoint,
        )
        for result in pool.imap_unordered(run, range(args.first_seed, args.first_seed + episodes)):
            results.append(result)
            print(json.dumps(result), file=file, flush=True)
            progress.console.print(result)
            succeeded = sum(r["success"] for r in results)
            progress.update(total, advance=1, info=f"{len(results)} of {episodes} done, {succeeded} succeeded")
        status.put(None)
        display.join()
    print(f"{succeeded}/{episodes} succeeded, {sum(r['tokens'] for r in results) / episodes:.0f} tokens per episode")
    if args.replay:
        for seed in range(args.first_seed, args.first_seed + episodes):
            replay(out / f"{seed:03d}")


if __name__ == "__main__":
    main()
