import json
import logging
from pathlib import Path

import numpy as np

logging.getLogger("robosuite_logs").disabled = True

import robosuite
from PIL import Image, ImageDraw
from robosuite.utils.placement_samplers import UniformRandomSampler

TASKS = json.loads(Path(__file__).with_name("tasks.json").read_text())
CUBE_RANGE = [-0.15, 0.15]
CAMERAS = ["agentview", "robot0_eye_in_hand"]
METERS_PER_UNIT = 0.05
RADIANS_PER_UNIT = 0.5
TOLERANCE = 0.004
TURN_TOLERANCE = np.radians(2)
MAX_MOVE_STEPS = 80
GRIPPER_STEPS = 15
GRIPPER = {"open": -1, "close": 1}
CURSOR_SCALE = 1000
LOOK_SIZE = 500
NAMES = {
    "cubeB": "green cube", "cube": "red cube", "RoundNut": "round nut", "SquareNut": "square nut", "peg1": "square peg",
    "peg2": "round peg", "Milk": "milk carton", "Bread": "bread", "Cereal": "cereal box", "Can": "can", "Visual": "marker",
    "bin1": "left bin", "bin2": "right bin", "Door_latch": "door handle", "Door_frame": "door frame", "Door": "door",
    "contact": "dirt", "table": "table", "gripper0": "gripper", "robot0": "robot", "fixed_mount0": "robot", "world": "floor",
}


class Env:
    def __init__(self, task, seed, cursor=False):
        self.cursor = [CURSOR_SCALE // 2] * 2 if cursor else None
        self.origin = np.array([0, 0, TASKS[task]["surface_height"]])
        options = {}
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
        wrist = wrist.rotate(180)
        if self.cursor:
            x, y = [value * size / CURSOR_SCALE for value in self.cursor]
            arm, pen = size // 60, ImageDraw.Draw(wrist)
            for slope in (-1, 1):
                pen.line([x - arm, y - slope * arm, x + arm, y + slope * arm], fill="red", width=max(size // 200, 1))
        return [front, wrist]

    def look(self):
        """Name the object under the cursor in the wrist image, and give its depth from the camera in meters."""
        sim, model = self.sim.sim, self.sim.sim.model
        # The camera image is upside down, and images() rotates it by 180 degrees, so only the columns are reversed here.
        column, row = [min(int(value * LOOK_SIZE / CURSOR_SCALE), LOOK_SIZE - 1) for value in self.cursor]
        pixel = row, LOOK_SIZE - 1 - column
        view = {"camera_name": CAMERAS[1], "width": LOOK_SIZE, "height": LOOK_SIZE}
        geom = sim.render(**view, segmentation=True)[pixel][1]
        near, far = model.vis.map.znear * model.stat.extent, model.vis.map.zfar * model.stat.extent
        depth = near / (1 - sim.render(**view, depth=True)[1][pixel] * (1 - near / far))
        body = model.body_id2name(model.geom_bodyid[geom])
        return next(name for prefix, name in NAMES.items() if body.startswith(prefix)), depth

    def step(self, velocity, spin):
        action = [*velocity, 0, 0, spin, GRIPPER[self.gripper]]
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

    def act(self, action):
        if "cursor" in action:
            self.cursor = action["cursor"]
        else:
            self.move(action["delta"], action["turn"])
            self.set_gripper(action["gripper"])

    def close(self):
        self.sim.close()


def describe(env, turn):
    x, y, z = 100 * env.tool()
    gripper = {"open": "open", "close": "closed"}[env.gripper]
    text = (
        f"Action {turn}. Tool point: x={x:.1f} y={y:.1f} z={z:.1f} cm. "
        f"Gripper {gripper}, width {100 * env.gripper_width():.1f} cm, angle {round(np.degrees(env.angle()))} degrees."
    )
    if env.cursor:
        name, depth = env.look()
        text += f" Cursor at {env.cursor}: {name}, {100 * depth:.1f} cm from the wrist camera."
    return text


def parse_action(text, cursor=False):
    action = json.loads(text.strip().rpartition("\n")[2])
    if cursor and "cursor" in action:
        x, y = [int(value) for value in action["cursor"]]
        if not (0 <= x <= CURSOR_SCALE and 0 <= y <= CURSOR_SCALE):
            raise ValueError(action["cursor"])
        return {"cursor": [x, y]}
    if action["gripper"] not in GRIPPER:
        raise ValueError(action["gripper"])
    delta = np.array([action["dx"], action["dy"], action["dz"]], dtype=float) / 100
    return {"delta": delta, "turn": np.radians(action.get("turn", 0)), "gripper": action["gripper"]}
