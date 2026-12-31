import json
import logging
from pathlib import Path

import numpy as np

logging.getLogger("robosuite_logs").disabled = True

import robosuite
from PIL import Image
from robosuite.controllers import load_composite_controller_config
from robosuite.utils.placement_samplers import UniformRandomSampler

TASKS = json.loads(Path(__file__).with_name("tasks.json").read_text())
CUBE_RANGE = [-0.15, 0.15]
CAMERAS = ["agentview", "robot0_eye_in_hand"]
RADIANS_PER_UNIT = 0.1
STIFFNESS = 150
TOLERANCE = np.radians(0.5)
MAX_MOVE_STEPS = 120
JOINTS = 7
GRIPPER_STEPS = 15
GRIPPER = {"open": -1, "close": 1}


class Env:
    def __init__(self, task, seed):
        self.origin = np.array([0, 0, TASKS[task]["surface_height"]])
        controller = load_composite_controller_config(robot="Panda")
        # The stiffness is the same as that of the default hand controller.
        controller["body_parts"]["right"].update(
            type="JOINT_POSITION", output_max=RADIANS_PER_UNIT, output_min=-RADIANS_PER_UNIT, kp=STIFFNESS,
        )
        options = {"controller_configs": controller}
        if task == "Lift":
            options["placement_initializer"] = UniformRandomSampler(
                "cube_sampler", x_range=CUBE_RANGE, y_range=CUBE_RANGE, reference_pos=self.origin, z_offset=0.01,
                ensure_object_boundary_in_range=False, rng=np.random.default_rng(seed),
            )
        self.sim = robosuite.make(task, robots="Panda", seed=seed, use_camera_obs=False, ignore_done=True, **options)
        # reset() builds a second simulator but leaves the first one open. Python then deletes the first one at a random
        # time, which also deletes the textures and image buffer of the second one. So close the first one now.
        self.sim.close()
        self.obs = self.sim.reset()
        self.start = self.rotation()
        self.set_gripper("open")

    def tool(self):
        return self.obs["robot0_eef_pos"] - self.origin

    def joints(self):
        return self.sim.sim.data.qpos[self.sim.robots[0]._ref_joint_pos_indexes].copy()

    def rotation(self):
        return self.sim.sim.data.site_xmat[self.sim.robots[0].eef_site_id["right"]].reshape(3, 3).copy()

    def angle(self):
        turned = self.rotation() @ self.start.T
        return np.arctan2(turned[1, 0] - turned[0, 1], turned[0, 0] + turned[1, 1])

    def gripper_width(self):
        return np.abs(self.obs["robot0_gripper_qpos"]).sum()

    def images(self, size):
        renders = [self.sim.sim.render(camera_name=camera, width=size, height=size) for camera in CAMERAS]
        front, wrist = [Image.fromarray(render[::-1]) for render in renders]
        return [front, wrist.rotate(180)]

    def step(self, velocity):
        action = [*velocity, GRIPPER[self.gripper]]
        self.obs, _, _, _ = self.sim.step(action[: self.sim.action_dim])
        self.success = bool(self.sim._check_success())

    def move(self, target):
        for _ in range(MAX_MOVE_STEPS):
            error = target - self.joints()
            if np.abs(error).max() < TOLERANCE:
                break
            self.step(np.clip(error / RADIANS_PER_UNIT, -1, 1))

    def set_gripper(self, gripper):
        self.gripper = gripper
        for _ in range(GRIPPER_STEPS):
            self.step([0] * JOINTS)

    def close(self):
        self.sim.close()


def describe(env, turn):
    x, y, z = 100 * env.tool()
    gripper = {"open": "open", "close": "closed"}[env.gripper]
    joints = ", ".join(f"{angle:.1f}" for angle in np.degrees(env.joints()))
    return (
        f"Action {turn}. Joints: [{joints}] degrees. Tool point: x={x:.1f} y={y:.1f} z={z:.1f} cm. "
        f"Gripper {gripper}, width {100 * env.gripper_width():.1f} cm, angle {round(np.degrees(env.angle()))} degrees."
    )


def parse_action(text):
    action = json.loads(text.strip().rpartition("\n")[2])
    if action["gripper"] not in GRIPPER:
        raise ValueError(action["gripper"])
    joints = np.radians(np.array(action["joints"], dtype=float))
    if joints.shape != (JOINTS,) or not np.isfinite(joints).all():
        raise ValueError(action["joints"])
    return joints, action["gripper"]
