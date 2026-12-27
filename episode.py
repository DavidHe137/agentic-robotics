import json
import re
from pathlib import Path
from string import Template

import numpy as np

from env import Env

MAX_ACTIONS = {7: 100}
IMAGE_SIZE = 1024
ASK = "The current camera frames follow. End your response with one json block containing the next action."


def parse(answer):
    action = json.loads(re.findall(r"```json\s*(.*?)```", answer, re.DOTALL)[-1])
    arm = action["arm"]
    return np.array([arm["x"], arm["y"], arm["z"]], dtype=float) / 100, float(arm["yaw"]), float(action["gripper"]["width"])


class Episode:
    def __init__(self, level, seed, out):
        self.out = Path(out)
        self.out.mkdir(parents=True)
        self.env = Env(level, seed)
        self.limit = MAX_ACTIONS.get(level, 30)
        self.system = Template(Path(__file__).with_name("prompt.txt").read_text()).substitute(task=self.env.task, actions=self.limit).strip()
        self.record = {"level": level, "seed": seed, "result": None, "correct": 0, "tower": self.env.tower, "system": self.system, "turns": []}
        self.pictures = [self.save(picture, f"picture{n}") for n, picture in enumerate(self.env.pictures, 1)]
        self.observe()

    def save(self, image, name):
        path = self.out / f"{name}.jpg"
        image.save(path, quality=95)
        return path

    def observe(self):
        (x, y, z), number = 100 * self.env.tool(), len(self.record["turns"])
        state = {"arm": {"x": x, "y": y, "z": z, "yaw": self.env.yaw()}, "gripper": {"width": 100 * self.env.width()}}
        self.state = json.dumps({part: {name: round(float(v), 2 if name == "yaw" else 1) + 0.0 for name, v in values.items()} for part, values in state.items()})
        self.images = [self.save(image, f"{number:02d}_{name}") for name, image in zip(["agentview", "wrist"], self.env.images(IMAGE_SIZE))]

    def message(self):
        first = not self.record["turns"]
        parts = [part for n, path in enumerate(self.pictures, 1) for part in (f"[picture {n}]", path)] if first else []
        return [*parts, f"{self.state}\n\n{ASK}", "[agentview]", self.images[0], "[wrist]", self.images[1]]

    def act(self, answer, **extra):
        turn = {"state": self.state, "answer": answer, **extra}
        self.record["turns"].append(turn)
        try:
            action = parse(answer)
        except (ValueError, KeyError, TypeError, IndexError) as error:
            turn["error"] = repr(error)
            action = np.zeros(3), 0.0, 0.0
        self.env.act(*action)
        self.record["result"] = self.env.result() or (f"{self.limit} actions" if len(self.record["turns"]) == self.limit else None)
        self.record["correct"], self.record["attached"] = self.env.correct(), self.env.attached
        self.observe()
        self.write()
        return self.record["result"]

    def write(self):
        (self.out / "episode.json").write_text(json.dumps(self.record, indent=1))
