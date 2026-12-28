import json
import sys
import time
from pathlib import Path

from env import Env, describe, parse_action
from record import describe_run, load_prompt, save

SETTINGS = {"model": "claude-opus-5-6", "player": "one Claude Code subagent per episode", "max_turns": 38}
IMAGE_SIZE = 1024
JPEG_QUALITY = 95


def act(env, turn):
    try:
        delta, spin, gripper = parse_action(env, turn["answer"])
    except (ValueError, KeyError, TypeError) as error:
        turn["error"] = repr(error)
        return
    env.move(delta, spin)
    env.set_gripper(gripper)


def finish(folder, seed, turns, success):
    seconds = round(sum(turn["seconds"] for turn in turns), 1)
    with open(folder.parent / "results.jsonl", "a") as file:
        print(json.dumps({"seed": seed, "success": success, "turns": len(turns), "tokens": None, "seconds": seconds}), file=file)
    print("DONE.", "The task succeeded." if success else "The task failed.")


def main():
    called = time.time()
    command, prompt, run, task, seed = sys.argv[1:]
    seed = int(seed)
    folder = Path(run).resolve() / task / f"{seed:03d}"
    system = load_prompt(prompt, task)
    turns = []
    if command == "start":
        folder.mkdir(parents=True)
        (folder.parent / "run.json").write_text(json.dumps(describe_run(SETTINGS), indent=1))
        save(folder, task, seed, system, turns, False)
        print(system)
    else:
        turns = json.loads((folder / "episode.json").read_text())["turns"]
    env = Env(task, seed)
    for turn in turns:
        act(env, turn)
    if command == "act":
        shown = (folder / f"{len(turns) + 1}_wrist.jpg").stat().st_mtime
        turn = {"observation": describe(env, len(turns) + 1), "thinking": "", "answer": sys.stdin.read().strip(), "tokens": None, "seconds": called - shown}
        turns.append(turn)
        act(env, turn)
        save(folder, task, seed, system, turns, env.success)
        if env.success or "error" in turn or len(turns) == SETTINGS["max_turns"]:
            return finish(folder, seed, turns, env.success)
    number = len(turns) + 1
    for name, image in zip(["front", "wrist"], env.images(IMAGE_SIZE)):
        image.save(folder / f"{number}_{name}.jpg", quality=JPEG_QUALITY)
        print(f"{name} camera: {folder}/{number}_{name}.jpg")
    print(describe(env, number))


if __name__ == "__main__":
    main()
