import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from env import CAMERAS, LiberoEnv, ServerContext

FPS = 20


def film(folder):
    record = json.loads((folder / "episode.json").read_text())
    env = LiberoEnv(**record["env"])
    observations = [env._open_scene()]
    reward = 0
    for turn in record["turns"]:
        turn["first_frame"] = len(observations) - 1
        for action in turn.get("actions", []):
            observation, reward, _, _ = env.scene.step(action)
            observations.append(observation)
        turn["last_frame"] = len(observations) - 1
    env._close_scene()
    if (reward > 0) != record["success"]:
        raise ValueError(f"{folder}: the replay differs from the recording")
    frames = [np.hstack([seen[LiberoEnv.OBSERVATION_KEY_BY_CAMERA[c]][::-1, ::-1] for c in CAMERAS]) for seen in observations]
    height, width, _ = frames[0].shape
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-",
         "-vf", "scale=640:-2", "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", "-crf", "28", "-g", str(FPS),
         "-movflags", "+faststart", folder / "film.mp4"],
        input=b"".join(frame.tobytes() for frame in frames), check=True,
    )
    record["fps"] = FPS
    (folder / "episode.json").write_text(json.dumps(record, indent=1))
    print(folder, flush=True)


if __name__ == "__main__":
    python = os.environ["LIBERO_PYTHON"]
    if sys.prefix != str(Path(python).parents[1]):
        [simulator], _ = LiberoEnv.setup_env(ServerContext({}, None, [], print))
        os.execve(python, [python, *sys.argv], simulator.variables)
    for path in sorted(Path(sys.argv[1]).glob("*/episode.json")):
        film(path.parent)
