import json
import re
import subprocess
import time
from pathlib import Path
from string import Template

import numpy as np
from PIL import Image

from env import Env
from robot import SIDES
from build import Build

ACTIONS_PER_PART = 30
IMAGE_SIZE, FILM_SIZE, FPS = (1024, 576), (640, 540), 5
CAMERAS = ["head", "left_wrist", "right_wrist"]
ARM = ["x", "y", "z", "roll", "pitch", "yaw"]
ASK = "The current camera frames follow. End your response with one json block containing the next action."


def parse(answer):
    action = json.loads(re.findall(r"```json\s*(.*?)```", answer, re.DOTALL)[-1])
    units = np.array([0.01] * 3 + [1.0] * 3)
    deltas = {side: units * [float(action[f"{side}_arm"][name]) for name in ARM] for side in SIDES}
    return deltas, {side: float(action[f"{side}_gripper"]["width"]) / 100 for side in SIDES}


def make(level, seed):
    """A level from 1 to 7, or a set such as wall, serpent-1 (the first bag only) wall-snap (with the simple snap),
    wall-studs (with the stud law), wall-real (with the stud law, and with real stud shapes for the part that an arm presses),
    or serpent-only3 (bag 3 only, the bags before it are built at the start)."""
    if level.isdigit():
        return Env(int(level), seed)
    name, *options = level.split("-")
    only = next((int(option[4:]) for option in options if option.startswith("only")), 0)
    return Build(name, seed, only or next((int(option) for option in options if option.isdigit()), None), "snap" not in options, max(only - 1, 0), "studs" in options or "real" in options, "real" in options)


def name_of(level):
    return f"level{level}" if str(level).isdigit() else str(level)


class Episode:
    def __init__(self, level, seed, out, model=None):
        self.out = Path(out)
        self.out.mkdir(parents=True)
        self.env = make(str(level), seed)
        self.limit = 30 if len(self.env.tower) < 4 else ACTIONS_PER_PART * (len(self.env.tower) - len(getattr(self.env, "fixed", ())))
        system = Template(Path(__file__).with_name("prompt.txt").read_text()).substitute(task=self.env.task, parts=self.env.parts, actions=self.limit, mistake="" if getattr(self.env, "press", False) else "after a wrong brick or a wrong position in a build, ").strip()
        self.record = {"task": name_of(level), "seed": seed, "model": model, "success": False, "end": None, "correct": 0, "attached": [], "tower": self.env.tower, "system": system, "fps": FPS, "turns": []}
        self.problem, self.frames, self.seen = None, 0, 0
        self.pictures = [self.save(picture, f"picture{n}") for n, picture in enumerate(self.env.pictures, 1)]
        self.video = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "{}x{}".format(*FILM_SIZE), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-threads", "1",
                                       "-pix_fmt", "yuv420p", "-crf", "28", "-movflags", "+faststart", self.out / "film.mp4"], stdin=subprocess.PIPE)
        self.env.robot.film = self.film
        self.film()
        self.observe()

    def film(self):
        width, height = FILM_SIZE[0], FILM_SIZE[0] * 9 // 16
        frame = Image.new("RGB", FILM_SIZE)
        frame.paste(self.env.render("head", width, height), (0, 0))
        for i, camera in enumerate(CAMERAS[1:]):
            frame.paste(self.env.render(f"{camera}_cam", width // 2, height // 2), (i * width // 2, height))
        self.video.stdin.write(frame.tobytes())
        self.frames += 1

    def save(self, image, name):
        path = self.out / f"{name}.jpg"
        image.save(path, quality=95)
        return path

    def observe(self):
        state, number = {}, len(self.record["turns"])
        for side in SIDES:
            position, rpy = self.env.robot.pose(side)
            state[f"{side}_arm"] = {name: round(float(v), digits) + 0.0 for name, v, digits in zip(ARM, [*100 * position, *rpy], [1] * 3 + [2] * 3)}
        state |= {f"{side}_gripper": {"width": round(100 * self.env.robot.width(side), 1) + 0.0} for side in SIDES}
        self.state = json.dumps(state)
        self.asked = time.time()
        self.images = [self.save(image, f"{number:03d}_{name}") for name, image in zip(CAMERAS, self.env.images(*IMAGE_SIZE))]

    def message(self):
        first = not self.record["turns"]
        parts = [part for n, path in enumerate(self.pictures, 1) for part in (f"[picture {n}]", path)] if first else []
        parts += [self.problem] if self.problem else []
        return [*parts, f"{self.state}\n\n{ASK}", *[part for name, path in zip(CAMERAS, self.images) for part in (f"[{name}]", path)]]

    def act(self, answer, **extra):
        turn = {"observation": f"{self.problem}\n\n{self.state}" if self.problem else self.state, "answer": answer, "thinking": "", "tokens": None, "seconds": round(time.time() - self.asked, 1), **extra, "first_frame": self.frames}
        self.record["turns"].append(turn)
        try:
            self.problem = self.env.act(*parse(answer))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            self.problem = "Nothing moved: the answer has no valid action."
            turn["error"] = repr(error)
        if hasattr(self.env, "events"):
            turn["events"] = self.env.events[self.seen:]
            self.seen = len(self.env.events)
        turn["last_frame"] = self.frames - 1
        end = self.env.result() or ("simulator fault" if self.env.data.warning.number.any() else None) or (f"{self.limit} actions" if len(self.record["turns"]) == self.limit else None)
        self.record["correct"], self.record["attached"] = self.env.correct(), self.env.attached
        self.observe()
        self.write(end)
        return end

    def write(self, end):
        self.record["success"], self.record["end"] = end == "success", end
        (self.out / "episode.json").write_text(json.dumps(self.record, indent=1))
        if end:
            self.video.communicate()
            row = {name: self.record[name] for name in ("task", "seed", "success", "end")}
            row |= {"turns": len(self.record["turns"]), "tokens": sum(turn["tokens"] or 0 for turn in self.record["turns"]) or None, "seconds": round(sum(turn["seconds"] for turn in self.record["turns"]), 1)}
            with open(self.out.parent / "results.jsonl", "a") as results:
                results.write(json.dumps(row) + "\n")
