import json
import logging

import numpy as np

logging.getLogger("robosuite_logs").disabled = True

import robosuite
from PIL import Image
from robosuite.utils.placement_samplers import UniformRandomSampler

TABLE = np.array([0.0, 0.0, 0.8])
CUBE_RANGE = [-0.15, 0.15]
CAMERAS = ["agentview", "robot0_eye_in_hand"]
METERS_PER_UNIT = 0.05
TOLERANCE = 0.004
MAX_MOVE_STEPS = 80
GRIPPER_STEPS = 15
GRIPPER = {"open": -1, "close": 1}


class Lift:
    def __init__(self, seed):
        placement = UniformRandomSampler(
            "cube_sampler", x_range=CUBE_RANGE, y_range=CUBE_RANGE, reference_pos=TABLE, z_offset=0.01,
            ensure_object_boundary_in_range=False, rng=np.random.default_rng(seed),
        )
        self.sim = robosuite.make(
            "Lift", robots="Panda", placement_initializer=placement, seed=seed, use_camera_obs=False, ignore_done=True,
        )
        self.obs = self.sim.reset()
        self.set_gripper("open")

    def tool(self):
        return self.obs["robot0_eef_pos"] - TABLE

    def gripper_width(self):
        left, right = self.obs["robot0_gripper_qpos"]
        return left - right

    def images(self, size):
        renders = [self.sim.sim.render(camera_name=camera, width=size, height=size) for camera in CAMERAS]
        return [Image.fromarray(render[::-1]) for render in renders]

    def step(self, velocity):
        self.obs, reward, _, _ = self.sim.step([*velocity, 0, 0, 0, GRIPPER[self.gripper]])
        self.success = reward > 0

    def move(self, delta):
        target = self.tool() + delta
        for _ in range(MAX_MOVE_STEPS):
            error = target - self.tool()
            if np.linalg.norm(error) < TOLERANCE:
                break
            self.step(np.clip(error / METERS_PER_UNIT, -1, 1))

    def set_gripper(self, gripper):
        self.gripper = gripper
        for _ in range(GRIPPER_STEPS):
            self.step([0, 0, 0])

    def close(self):
        self.sim.close()


def describe(env, turn):
    x, y, z = 100 * env.tool()
    gripper = {"open": "open", "close": "closed"}[env.gripper]
    return f"Action {turn}. Tool point: x={x:.1f} y={y:.1f} z={z:.1f} cm. Gripper {gripper}, width {100 * env.gripper_width():.1f} cm."


def parse_action(text):
    action = json.loads(text.strip().rpartition("\n")[2])
    if action["gripper"] not in GRIPPER:
        raise ValueError(action["gripper"])
    return np.array([action["dx"], action["dy"], action["dz"]], dtype=float) / 100, action["gripper"]
