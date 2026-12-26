"""Inkling 2 Mini without BrickWright: the paper's baseline prompt, a shell and the LDraw library. Usage: alone.py NAME OUT EFFORT"""
import json, os, subprocess, sys
from pathlib import Path

import litellm

LIMIT, TURNS = 48000, 200
NOTES = ("Stop here: the conversation is almost full and will restart. Reply in plain text, with no tool call, with notes to yourself: "
         "the design you settled on, every part you will use (part id, size, how it is placed), format facts you learned, "
         "what is done and the next step. Only these notes and the files in the workspace will be kept.")
name, out, effort = sys.argv[1], Path(sys.argv[2]).resolve(), sys.argv[3]
caption = json.load(open(Path(__file__).parent / "prompts.json"))[name]
work = out / "alone" / name
work.mkdir(parents=True)
(work / "ldraw").symlink_to(os.environ["LDRAW_LIBRARY_PATH"])
PROMPT = f"""Build a LEGO model matching the following description. Save the complete LDraw code in model.ldr in the current workspace.

The model must be an assembly of real, existing LEGO parts from the LDraw parts catalogue, referenced by their exact .dat filenames. Use only type-0 comments and metadata and type-1 part or submodel references. Do not emit type-2, type-3, type-4, or type-5 geometry, invent part IDs, or define custom part geometry. If you use MPD submodels, embed them in model.ldr and build each entirely from catalogued parts. Every leaf reference must resolve to a real catalogue part.

Avoid colliding or floating parts. If the model depicts a single object, all its parts must form one connected component through valid LEGO connections.

Description: {caption}"""
SYSTEM = "You are a coding agent. Work in the current directory with the bash tool; the LDraw parts library is in ./ldraw. Python 3 is available. Finish the task without asking questions, then reply without a tool call."
TOOLS = [{"type": "function", "function": {"name": "bash", "description": "Run a bash command in the workspace and return its output (cut to 8000 characters).",
          "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}]
home = Path("/tmp/home") / name
home.mkdir(parents=True, exist_ok=True)
env = {"PATH": os.environ["PATH"], "HOME": str(home)}
log = open(out / f"alone-{name}.messages.jsonl", "w", buffering=1)
messages, resets = [], 0


def add(m):
    messages.append(m)
    log.write(json.dumps(m) + "\n")


def start(extra=""):
    messages.clear()
    add({"role": "system", "content": SYSTEM})
    add({"role": "user", "content": PROMPT + extra})


def ask(extra=(), effort=effort):
    return litellm.completion(model="openai/inkling", api_key="proxy", api_base=f"http://127.0.0.1:8080/alone-{name}/v1", messages=[*messages, *extra],
                              tools=TOOLS, reasoning_effort=effort, allowed_openai_params=["reasoning_effort"], timeout=1800)


def restart():
    try:
        m = ask([{"role": "user", "content": NOTES}], "low").choices[0].message
        text = m.content or getattr(m, "reasoning_content", None) or "none"
    except litellm.BadRequestError as exc:
        print("no notes", repr(exc)[:300], flush=True)
        text = "none"
    start("\n\nYou are continuing earlier work; the conversation was restarted to save space. Your files are still in the workspace. Your notes:\n\n" + text)


start()
tokens = truncated = turn = 0
for turn in range(1, TURNS + 1):
    if tokens > LIMIT:
        resets += 1
        restart()
    try:
        r = ask()
    except litellm.BadRequestError as exc:
        print("context reset after", repr(exc)[:300], flush=True)
        resets += 1
        restart()
        r = ask()
    tokens = r.usage.total_tokens
    m = r.choices[0].message
    calls = m.tool_calls or []
    a = {"role": "assistant", "content": m.content or ""}
    if getattr(m, "reasoning_content", None):
        a["reasoning_content"] = m.reasoning_content
    if calls:
        a["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}} for c in calls]
    add(a)
    if not calls:
        if r.choices[0].finish_reason == "length" and truncated < 3:
            truncated += 1
            add({"role": "user", "content": "Your last reply was cut off at the output limit. Work in smaller steps."})
            continue
        break
    for c in calls:
        try:
            p = subprocess.run(["bash", "-c", json.loads(c.function.arguments)["command"]], cwd=work, env=env, capture_output=True, text=True, errors="replace", timeout=120)
            result = f"exit {p.returncode}\n{p.stdout}{p.stderr}"
        except Exception as exc:
            result = repr(exc)
        add({"role": "tool", "tool_call_id": c.id, "content": result if len(result) < 8000 else result[:4000] + "\n...\n" + result[-4000:]})
    print(name, turn, tokens, calls[-1].function.arguments[:120], flush=True)
json.dump({"turns": turn, "resets": resets, "truncated": truncated}, open(work / "run.json", "w"))
