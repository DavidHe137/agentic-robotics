import getpass
import json
import math
import os
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ENVS = ROOT / "simulator/envs"
sys.path.insert(0, str(ROOT / "pear"))
os.environ.setdefault("USER", getpass.getuser())
os.environ["LIBERO_PYTHON"] = str(ENVS / "libero/bin/python")
os.environ["LIBERO_MESA_DIR"] = str(ENVS / "mesa")
os.environ["LIBERO_CONFIG_PATH"] = str(ENVS / "libero/etc/libero")

from pear.agent_loop.protocol import JsonBlockProtocol
from pear.envs.libero.env import LiberoEnv
from pear.sim.schemas import ServerContext

SUITES = ["libero_goal", "libero_spatial", "libero_object", "libero_10"]
CAMERAS = LiberoEnv.CAMERAS
FIRST_TRIAL = 40
REMINDER = "The current camera frames follow. End your response with one json block containing the next action."

CHANGE_TEXT = """The action changes the listed quantities by these amounts:

{"<part>": {"<quantity>": <change>, ...}, ...}

Write the change of every quantity; 0 leaves a quantity as it is."""
TARGET_TEXT = """The action moves the listed quantities to these target values:

{"<part>": {"<quantity>": <target>, ...}, ...}

Write the target of every quantity; its current value leaves a quantity as it is."""
IMAGE_SIZE = 1024
WIDTH_TOLERANCE = 1.0
TARGET = os.environ.get("ACTION") == "target"
FACTS = json.loads((ROOT / "facts.json").read_text())


def facts(task):
    known = FACTS[task]
    tops = ", ".join(f"{name} z={top:.1f}" for name, top in known["tops"].items())
    return f"""
- the positions of the arm, the camera, the table and the objects are all measured from the robot's base, which is at x=0, y=0, z=0.
- the agentview camera is at {known["camera"]} and has a 45 degree field of view; its image is mirrored, so +y is toward its left.
- the table is at z={known["table"]:.1f}. The tops of the things on it are at: {tops}. To grasp an object, the tool point must be between the table and the object's top when the gripper closes.
- before each move, compute the x and y of what you are moving to from where it appears in agentview and the camera pose above."""


def fill(action, state):
    kept = state if TARGET else {part: dict.fromkeys(names, 0) for part, names in LiberoEnv.SCHEMA.items()}
    return {**kept, **{part: {**kept.get(part, {}), **values} for part, values in action.items()}}


def target_to_change(target, state):
    arm = {name: value - state["arm"][name] for name, value in target["arm"].items()}
    for name in ["roll", "pitch", "yaw"]:
        arm[name] = math.remainder(arm[name], 2 * math.pi)
    width = target["gripper"]["width"] - state["gripper"]["width"]
    return {"arm": arm, "gripper": {"width": width if abs(width) > WIDTH_TOLERANCE else 0}}


class Episode:
    def __init__(self, folder, record):
        self.folder, self.record = folder, record
        [self.simulator], _ = LiberoEnv.setup_env(ServerContext({}, folder, [], print))
        self.simulator.start()
        if not self.simulator.wait_ready(LiberoEnv.START_TIMEOUT_S):
            raise RuntimeError(self.simulator.log_path.read_text())

    @classmethod
    def start(cls, folder, suite, task_id, trial, model):
        folder.mkdir(parents=True)
        episode = cls(folder, {
            "task": f"{suite}/{task_id}", "seed": trial, "model": model, "success": False, "end": None, "turns": [],
            "env": {"suite": suite, "task_id": task_id, "trial_id": trial},
        })
        result = episode.call(None)
        template = (ROOT / "pear/pear/envs/system_prompt.md").read_text()
        assert CHANGE_TEXT in template
        if TARGET:
            template = template.replace(CHANGE_TEXT, TARGET_TEXT)
        episode.record["system"] = JsonBlockProtocol.system_prompt(
            template, LiberoEnv.ENVIRONMENT_PROMPT + facts(episode.record["task"]), result["instruction"]
        )
        episode.observe(result)
        return episode

    @classmethod
    def load(cls, folder):
        return cls(folder, json.loads((folder / "episode.json").read_text()))

    def call(self, action):
        history = [step for turn in self.record["turns"] for step in turn.get("actions", [])]
        request = {"env_args": self.record["env"], "history": history, "action": action}
        result = pickle.loads(self.simulator.call(request, LiberoEnv.ROLLOUT_TIMEOUT_S))
        if "error" in result:
            raise RuntimeError(result["error"])
        return result

    def observe(self, result):
        turns = self.record["turns"]
        turns.append({"observation": JsonBlockProtocol.turn_text(result["state"], REMINDER)})
        self.images = [self.folder / f"{len(turns)}_{camera}.png" for camera in CAMERAS]
        for path, image in zip(self.images, result["images"]):
            image.resize((IMAGE_SIZE, IMAGE_SIZE)).save(path)
        self.save()

    def act(self, answer, **details):
        turn = self.record["turns"][-1]
        turn.update(answer=answer, **details)
        state = json.loads(turn["observation"].partition("\n")[0])
        try:
            action = fill(json.loads(JsonBlockProtocol.JSON_BLOCK_PATTERN.findall(answer)[-1]), state)
            JsonBlockProtocol.check_action(action, LiberoEnv.SCHEMA)
        except (IndexError, TypeError, ValueError) as error:
            turn["error"] = repr(error)
            return self.finish("invalid action")
        result = self.call(target_to_change(action, state) if TARGET else action)
        turn["actions"], turn["outcome"] = result["actions"], result["outcome"]
        if result["done"]:
            self.record["success"] = sum(result["rewards"]) > 0
            return self.finish("success" if self.record["success"] else "out of steps")
        self.observe(result)

    def finish(self, end):
        self.record["end"] = end
        self.save()

    def save(self):
        (self.folder / "episode.json").write_text(json.dumps(self.record, indent=1))

    def close(self):
        self.simulator.close()
        self.simulator.wait_or_kill(30)
