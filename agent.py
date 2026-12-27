import base64
import json
import multiprocessing
import sys
import time
from pathlib import Path

import tinker
from tml_renderers import renderers
from tml_renderers.chat import MessageList, Text, Thinking
from tml_renderers.tinker import token_spans_to_tinker_model_input

from episode import Episode

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
EFFORT = 0.5
TEMPERATURE = 1.0
MAX_TOKENS = 8192
CONTEXT = 65536
WORKERS = 4
SAMPLE_TIMEOUT = 900


def chat(role, content):
    return MessageList.from_openai_chat_dicts([{"role": role, "content": content}]).messages


def user(message):
    url = lambda path: "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
    return chat("user", [{"type": "image_url", "image_url": {"url": url(part)}} if isinstance(part, Path) else {"type": "text", "text": part} for part in message])


def run(job):
    out, level, seed = job
    episode = Episode(level, seed, out / f"level{level}" / f"{seed:03d}", MODEL)
    service = tinker.ServiceClient()
    sampler = service.create_sampling_client(base_model=MODEL)
    sampler = sampler.result() if hasattr(sampler, "result") else sampler
    renderer = renderers.Inkling2(EFFORT)
    params = tinker.SamplingParams(max_tokens=MAX_TOKENS, temperature=TEMPERATURE, stop=renderer.stop())
    messages, result, tokens = chat("system", episode.record["system"]), None, 0
    while not result:
        messages += user(episode.message())
        spans, parser = renderer.render_for_completion(messages)
        prompt = token_spans_to_tinker_model_input(spans)
        if prompt.length + MAX_TOKENS > CONTEXT:
            result = "context full"
            episode.write(result)
            break
        start = time.time()
        reply = sampler.sample(prompt, 1, params).result(timeout=SAMPLE_TIMEOUT).sequences[0].tokens
        tokens += len(reply)
        thinking, answer = renderer.tokenizer.decode(reply), ""
        try:
            parsed = list(parser.parse_tokens(reply))
            thinking = "".join(m.content.text for m in parsed if isinstance(m.content, Thinking))
            answer = "".join(m.content.text for m in parsed if isinstance(m.content, Text))
        except ValueError:
            parsed = chat("assistant", "No answer.")
        messages += parsed
        result = episode.act(answer, thinking=thinking, tokens=len(reply), seconds=round(time.time() - start, 1))
    service.close("success")
    return {"level": level, "seed": seed, "result": result, "correct": episode.record["correct"], "actions": len(episode.record["turns"]), "tokens": tokens}


if __name__ == "__main__":
    jobs = [(Path(sys.argv[1]), int(sys.argv[2]), seed) for seed in range(*map(int, sys.argv[3].split(":")))]
    with multiprocessing.get_context("spawn").Pool(WORKERS, maxtasksperchild=1) as pool:
        for row in pool.imap_unordered(run, jobs):
            print(json.dumps(row), flush=True)
