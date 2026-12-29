import argparse
import base64
import functools
import io
import itertools
import json
import multiprocessing
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from string import Template

import tinker
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Column
from tml_renderers import renderers
from tml_renderers.chat import MessageList, Text, Thinking
from tml_renderers.tinker import token_spans_to_tinker_model_input

from env import TABLES, TASKS, Env, describe, parse_action
from replay import replay

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.5
TEMPERATURE = 1.0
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


def transcript(record):
    lines = [record["system"]]
    for number, turn in enumerate(record["turns"], 1):
        lines += [f"## {turn['observation']}", f"![]({number}_front.jpg) ![]({number}_wrist.jpg)", turn["thinking"]]
        lines.append(f"**{turn['answer'] or 'No answer'}**")
        if "error" in turn:
            lines.append(f"No valid action: {turn['error']}")
    return "\n\n".join(lines) + "\n"


def save(out, task, seed, table, step, position, system, turns, success):
    record = {"task": task, "seed": seed, "table": table, "step": step, "position": position, "success": success, "system": system, "turns": turns}
    (out / "episode.json").write_text(json.dumps(record, indent=1))
    (out / "transcript.md").write_text(transcript(record))


def episode(seed, task, table, step, position, system, out, status):
    out = out / f"{seed:03d}"
    out.mkdir(parents=True)
    status.put((seed, "starting", 0, ""))
    renderer = renderers.Inkling2(EFFORT)
    params = tinker.SamplingParams(max_tokens=MAX_TOKENS, temperature=TEMPERATURE, stop=renderer.stop())
    sampler = model()
    env = Env(task, seed, table)
    messages = system_message(system)
    turns = []
    action = ""
    for number in itertools.count(1):
        images, observation = env.images(IMAGE_SIZE), describe(env, number, position)
        messages += user_message(images, observation)
        for name, image in zip(["front", "wrist"], images):
            image.save(out / f"{number}_{name}.jpg", quality=JPEG_QUALITY)

        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        if prompt.length + MAX_TOKENS > CONTEXT:
            break
        status.put((seed, f"action {number} thinking", prompt.length, action))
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
            delta, spin, gripper = parse_action(turn["answer"], step)
        except (ValueError, KeyError, TypeError) as error:
            turn["error"] = repr(error)
            break
        action = turn["answer"].strip().rpartition("\n")[2]
        status.put((seed, f"action {number} moving", prompt.length, action))
        save(out, task, seed, table, step, position, system, turns, env.success)
        messages += parsed
        env.move(delta, spin)
        env.set_gripper(gripper)
        if env.success:
            break
    env.close()
    save(out, task, seed, table, step, position, system, turns, env.success)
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


def git(*command):
    return subprocess.run(["git", *command], cwd=Path(__file__).parent, capture_output=True, text=True, check=True).stdout


def describe_run():
    return {
        "command": sys.argv, "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD").strip(), "uncommitted": git("diff", "HEAD"),
        "model": MODEL, "effort": EFFORT, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "context": CONTEXT,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("out", type=Path)
    parser.add_argument("episodes", type=int)
    parser.add_argument("--task", default="Lift", choices=TASKS)
    parser.add_argument("--table", default=TABLES[0], choices=TABLES)
    parser.add_argument("--step", type=float, help="cm that a move of 1 covers. The model outputs fractions of it and is not told it.")
    parser.add_argument("--no-position", action="store_true", help="do not tell the model the position of the tool point")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    prompt, out, episodes = args.prompt, args.out, args.episodes
    system = Path(__file__).with_name("prompts").joinpath(f"{prompt}.txt").read_text().strip()
    system = Template(system).substitute(TASKS[args.task])
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps(describe_run(), indent=1))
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
        for result in pool.imap_unordered(functools.partial(episode, task=args.task, table=args.table, step=args.step, position=not args.no_position, system=system, out=out, status=status), range(episodes)):
            results.append(result)
            print(json.dumps(result), file=file, flush=True)
            progress.console.print(result)
            succeeded = sum(r["success"] for r in results)
            progress.update(total, advance=1, info=f"{len(results)} of {episodes} done, {succeeded} succeeded")
        status.put(None)
        display.join()
    print(f"{succeeded}/{episodes} succeeded, {sum(r['tokens'] for r in results) / episodes:.0f} tokens per episode")
    if args.replay:
        for seed in range(episodes):
            replay(out / f"{seed:03d}")


if __name__ == "__main__":
    main()
