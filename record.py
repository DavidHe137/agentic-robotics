import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from string import Template

from env import TASKS


def load_prompt(name, task):
    text = Path(__file__).with_name("prompts").joinpath(f"{name}.txt").read_text().strip()
    return Template(text).substitute(TASKS[task])


def has_cursor(system):
    return '"cursor"' in system


def transcript(record):
    lines = [record["system"]]
    for number, turn in enumerate(record["turns"], 1):
        lines += [f"## {turn['observation']}", f"![]({number}_front.jpg) ![]({number}_wrist.jpg)", turn["thinking"]]
        lines.append(f"**{turn['answer'] or 'No answer'}**")
        if "error" in turn:
            lines.append(f"No valid action: {turn['error']}")
    return "\n\n".join(lines) + "\n"


def save(out, task, seed, system, turns, success):
    record = {"task": task, "seed": seed, "success": success, "system": system, "turns": turns}
    (out / "episode.json").write_text(json.dumps(record, indent=1))
    (out / "transcript.md").write_text(transcript(record))


def git(*command):
    return subprocess.run(["git", *command], cwd=Path(__file__).parent, capture_output=True, text=True, check=True).stdout


def describe_run(settings):
    return {
        "command": sys.argv, "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD").strip(), "uncommitted": git("diff", "HEAD"), **settings,
    }
