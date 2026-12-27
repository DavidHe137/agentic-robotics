import sys
import time
from pathlib import Path

from env import Episode

command, folder = sys.argv[1], Path(sys.argv[2])
if command == "start":
    suite, task_id, trial, model = sys.argv[3:]
    episode = Episode.start(folder, suite, int(task_id), int(trial), model)
    print(episode.record["system"], "\n")
else:
    seconds = time.time() - (folder / "episode.json").stat().st_mtime
    episode = Episode.load(folder)
    if episode.record["end"]:
        sys.exit(f"The episode already ended: {episode.record['end']}")
    episode.act(sys.stdin.read(), thinking="", tokens=None, seconds=seconds)
episode.close()
if episode.record["end"]:
    print("EPISODE ENDED:", episode.record["end"])
else:
    print(episode.record["turns"][-1]["observation"])
    for path in episode.images:
        print(f"[{path.stem.partition('_')[2]}] {path.resolve()}")
