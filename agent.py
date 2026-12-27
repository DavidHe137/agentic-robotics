import argparse
import base64
import functools
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

import tinker
from tml_renderers import renderers
from tml_renderers.chat import MessageList, Text, Thinking
from tml_renderers.tinker import token_spans_to_tinker_model_input

from env import CAMERAS, FIRST_TRIAL, IMAGE_SIZE, SUITES, TARGET, Episode

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.5
TEMPERATURE = 1.0
CONTEXT = 65536
MIN_REPLY = 1024
REPLY_TIMEOUT = 1800
WORKERS = 4


def message(role, content):
    return MessageList.from_openai_chat_dicts([{"role": role, "content": content}]).messages


def observation(text, images):
    content = [{"type": "text", "text": text}]
    for camera, path in zip(CAMERAS, images):
        url = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
        content += [{"type": "text", "text": f"[{camera}]"}, {"type": "image_url", "image_url": {"url": url}}]
    return message("user", content)


def play(sampler, folder, suite, task_id, trial):
    renderer = renderers.Inkling2(EFFORT)
    episode = Episode.start(folder, suite, task_id, trial, MODEL)
    record = episode.record
    messages = message("system", record["system"])
    while record["end"] is None:
        messages += observation(record["turns"][-1]["observation"], episode.images)
        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        room = CONTEXT - prompt.length
        if room < MIN_REPLY:
            record["turns"].pop()
            episode.finish("out of context")
            break
        params = tinker.SamplingParams(max_tokens=room, temperature=TEMPERATURE, stop=renderer.stop())
        start = time.time()
        reply = sampler.sample(prompt, 1, params).result(timeout=REPLY_TIMEOUT).sequences[0].tokens
        details = {"tokens": len(reply), "seconds": time.time() - start}
        try:
            parsed = list(parser.parse_tokens(reply))
        except ValueError:
            episode.act("", thinking=renderer.tokenizer.decode(reply), **details)
            break
        thinking = "".join(m.content.text for m in parsed if isinstance(m.content, Thinking))
        answer = "".join(m.content.text for m in parsed if isinstance(m.content, Text))
        messages += parsed
        episode.act(answer, thinking=thinking, **details)
    episode.close()
    turns = record["turns"]
    return {
        "task": record["task"], "seed": trial, "success": record["success"], "end": record["end"], "turns": len(turns),
        "tokens": sum(turn["tokens"] for turn in turns), "seconds": round(sum(turn["seconds"] for turn in turns), 1),
    }


def git(*command):
    return subprocess.run(["git", *command], cwd=Path(__file__).parent, capture_output=True, text=True, check=True).stdout


def describe_run():
    return {
        "command": sys.argv, "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD").strip(), "uncommitted": git("diff", "HEAD"),
        "model": MODEL, "effort": EFFORT, "temperature": TEMPERATURE, "context": CONTEXT, "action": "target" if TARGET else "change",
        "image_size": IMAGE_SIZE,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("task", type=int)
    parser.add_argument("out", type=Path)
    parser.add_argument("episodes", type=int)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    (args.out / "run.json").write_text(json.dumps(describe_run(), indent=1))
    service = tinker.ServiceClient()
    sampler = service.create_sampling_client(base_model=MODEL).result(timeout=REPLY_TIMEOUT)
    run = functools.partial(play, sampler)
    with ThreadPoolExecutor(WORKERS) as pool, open(args.out / "results.jsonl", "w") as file:
        trials = range(FIRST_TRIAL, FIRST_TRIAL + args.episodes)
        jobs = {pool.submit(run, args.out / f"{trial:03d}", args.suite, args.task, trial): trial for trial in trials}
        for job in as_completed(jobs):
            result = {"seed": jobs[job], "crash": repr(job.exception())} if job.exception() else job.result()
            print(json.dumps(result), file=file, flush=True)
            print(result, flush=True)
    service.close("success")


if __name__ == "__main__":
    main()
