"""BrickWright's own agent loop, with Inkling 2 Mini as the model. Usage: build.py NAME OUT EFFORT

The only change: Inkling's context is 64K, so when a conversation gets close to it the model writes itself notes, and a new
conversation starts from those notes and the current build.py. (The first run restarted without notes, and the model then
searched for the same parts again and again.)
"""
import json, os, sys
from pathlib import Path

import litellm
from brickwright.config import Config, Effort
from brickwright.driver import loop, run_agent
from brickwright.driver.messages import system_message, user_message
from brickwright.record import Record

LIMIT = 48000
NOTES = ("Stop here: the conversation is almost full and will restart. Reply in plain text, with no tool call, with notes to yourself: "
         "the design you settled on, every part you will use (part id, size, connectors, how it is placed), API facts you learned, "
         "what is done and the next step. Only these notes and build.py will be kept.")
name, out, effort = sys.argv[1], Path(sys.argv[2]), sys.argv[3]


def main():
    litellm.register_model({"openai/inkling": {"input_cost_per_token": 0, "output_cost_per_token": 0, "litellm_provider": "openai", "mode": "chat"}})
    os.environ.update(OPENAI_API_KEY="proxy", OPENAI_BASE_URL=f"http://127.0.0.1:8080/bw-{name}/v1")
    config = Config(records_dir=out / "records" / name, model="openai/inkling", effort=Effort(effort), request_timeout=1800)
    record = Record.create(config, prompt=json.load(open(Path(__file__).parent / "prompts.json"))[name])
    state = {"tokens": 0, "resets": 0}

    class Transcript(loop.Transcript):
        def __init__(self, path):
            super().__init__(path)
            state["t"] = self

    def notes(kw):
        try:
            m = litellm.completion(messages=state["t"].messages + [{"role": "user", "content": NOTES}], **{**kw, "reasoning_effort": "low"}).choices[0].message
            return m.content or getattr(m, "reasoning_content", None) or "none"
        except litellm.BadRequestError as exc:
            print("no notes", repr(exc)[:300], flush=True)
            return "none"

    def reset(kw):
        text = notes(kw)
        report = record.report_path.read_text() if record.report_path.exists() else "none yet"
        state["t"].reset([system_message(config), user_message(record), {"role": "user", "content":
            f"You are continuing earlier work on this build; the conversation was restarted to save space. Your notes:\n\n{text}\n\nHere is the current "
            f"build.py:\n\n```python\n{record.read_build()}\n```\n\nLast validation report:\n{report[:6000]}\n\n"
            "Carry on from here, then validate and finalize."}])
        state["resets"] += 1

    def complete(messages, **kw):
        kw.pop("cache_control_injection_points", None)
        kw["allowed_openai_params"] = ["reasoning_effort"]
        if state["tokens"] > LIMIT:
            reset(kw)
        try:
            r = litellm.completion(messages=state["t"].messages, **kw)
        except litellm.BadRequestError as exc:
            print("context reset after", repr(exc)[:300], flush=True)
            reset(kw)
            r = litellm.completion(messages=state["t"].messages, **kw)
        state["tokens"] = r.usage.total_tokens
        return r

    loop.Transcript = Transcript
    loop.litellm_complete = lambda: complete
    try:
        run_agent(record, config)
    finally:
        (out / "records" / name / "resets.json").write_text(json.dumps(state["resets"]))


if __name__ == "__main__":
    main()
