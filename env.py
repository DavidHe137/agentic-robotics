import json
import logging
from pathlib import Path

import numpy as np

logging.getLogger("robosuite_logs").disabled = True

import robosuite
from PIL import Image
from robosuite.utils.placement_samplers import UniformRandomSampler

TASKS = json.loads(Path(__file__).with_name("tasks.json").read_text())
CUBE_RANGE = [-0.15, 0.15]
TABLES = ["ceramic", "light-wood", "dark-wood", "wood-tiles", "light-gray-floor-tile"]
CAMERAS = ["agentview", "robot0_eye_in_hand"]
METERS_PER_UNIT = 0.05
RADIANS_PER_UNIT = 0.5
TOLERANCE = 0.004
TURN_TOLERANCE = np.radians(2)
MAX_MOVE_STEPS = 80
GRIPPER_STEPS = 15
GRIPPER = {"open": -1, "close": 1}


class Env:
    def __init__(self, task, seed, table=TABLES[0]):
        self.origin = np.array([0, 0, TASKS[task]["surface_height"]])
        options = {}
        if task == "Lift":
            options["placement_initializer"] = UniformRandomSampler(
                "cube_sampler", x_range=CUBE_RANGE, y_range=CUBE_RANGE, reference_pos=self.origin, z_offset=0.01,
                ensure_object_boundary_in_range=False, rng=np.random.default_rng(seed),
            )
        self.sim = robosuite.make(task, robots="Panda", seed=seed, use_camera_obs=False, ignore_done=True, **options)
        self.sim.set_xml_processor(lambda xml: xml.replace("textures/ceramic.png", f"textures/{table}.png"))
        # reset() builds a second simulator but leaves the first one open. Python then deletes the first one at a random
        # time, which also deletes the textures and image buffer of the second one. So close the first one now.
        self.sim.close()
        self.obs = self.sim.reset()
        self.start = self.rotation()
        self.set_gripper("open")

    def tool(self):
        return self.obs["robot0_eef_pos"] - self.origin

    def rotation(self):
        return self.sim.sim.data.site_xmat[self.sim.robots[0].eef_site_id["right"]].reshape(3, 3).copy()

    def angle(self):
        turned = self.rotation() @ self.start.T
        return np.arctan2(turned[1, 0] - turned[0, 1], turned[0, 0] + turned[1, 1])

    def gripper_width(self):
        return np.abs(self.obs["robot0_gripper_qpos"]).sum()

    def images(self, size):
        renders = [self.sim.sim.render(camera_name=camera, width=size, height=size) for camera in CAMERAS]
        return [Image.fromarray(render[::-1]) for render in renders]

    def step(self, velocity, spin, tilt=(0, 0)):
        action = [*velocity, *tilt, spin, GRIPPER[self.gripper]]
        self.obs, _, _, _ = self.sim.step(action[: self.sim.action_dim])
        self.success = bool(self.sim._check_success())

    def move(self, delta, turn):
        target, target_angle = self.tool() + delta, self.angle() + turn
        for _ in range(MAX_MOVE_STEPS):
            error = target - self.tool()
            angle_error = (target_angle - self.angle() + np.pi) % (2 * np.pi) - np.pi
            if np.linalg.norm(error) < TOLERANCE and abs(angle_error) < TURN_TOLERANCE:
                break
            self.step(np.clip(error / METERS_PER_UNIT, -1, 1), np.clip(angle_error / RADIANS_PER_UNIT, -1, 1))

    def set_gripper(self, gripper):
        self.gripper = gripper
        for _ in range(GRIPPER_STEPS):
            self.step([0, 0, 0], 0)

    def close(self):
        self.sim.close()


def describe(env, turn, position=True):
    x, y, z = 100 * env.tool()
    point = f"Tool point: x={x:.1f} y={y:.1f} z={z:.1f} cm. " if position else ""
    gripper = {"open": "open", "close": "closed"}[env.gripper]
    return (
        f"Action {turn}. {point}"
        f"Gripper {gripper}, width {100 * env.gripper_width():.1f} cm, angle {round(np.degrees(env.angle()))} degrees."
    )


def parse_action(text, step=None):
    action = json.loads(text.strip().rpartition("\n")[2])
    if action["gripper"] not in GRIPPER:
        raise ValueError(action["gripper"])
    delta = np.array([action["dx"], action["dy"], action["dz"]], dtype=float)
    if step:  # Each number is a fraction of a fixed distance of `step` cm. The model does not know the distance.
        delta = step * np.clip(delta, -1, 1)
    delta = delta / 100
    return delta, np.radians(action.get("turn", 0)), action["gripper"]
