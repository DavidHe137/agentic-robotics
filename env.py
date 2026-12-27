import logging
import os

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np

logging.getLogger("robosuite_logs").disabled = True

import robosuite.utils.transform_utils as T
from PIL import Image
from robosuite.environments.manipulation.lift import Lift
from robosuite.models.objects import BoxObject
from robosuite.models.tasks import ManipulationTask
from robosuite.utils.mjcf_utils import new_element
from robosuite.utils.placement_samplers import UniformRandomSampler

LEVELS = {
    1: "Lift the {new} brick off the table.",
    2: "Attach the {new} brick to the gray plate. Any position on the plate is right.",
    3: "Attach the {new} brick on top of the {old} brick that is on the gray plate. The long side of the {new} brick must be along {along}. "
       "The center of the {new} brick must be {dx:+d} studs in x and {dy:+d} studs in y from the center of the {old} brick.",
    4: "The first two pictures show a build from straight above, before and after one brick was added. +x points toward the bottom of these pictures and +y toward their right. "
       "The build on the gray plate now looks like the first picture. Attach the same brick in the same place, so that it looks like the second picture.",
    5: "The first three pictures show a build from straight above, after step 1, step 2 and step 3. Each step adds one brick on top. +x points toward the bottom of these pictures and +y toward their right. "
       "Make the same build on the gray plate, in the same order. The build may stand anywhere on the plate, but do not turn it.",
    6: "An example tower of three bricks stands on the table near the agentview camera. Make the same tower on the gray plate, with the same colors, order, directions and stud offsets. "
       "The copy may stand anywhere on the plate, but do not turn it. Do not touch the example tower.",
    7: "The first ten pictures show a build on the gray plate from straight above, after each of its 10 steps. Each step adds one brick. +x points toward the bottom of these pictures and +y toward their right. "
       "Make the same build on the gray plate. Each brick must be on exactly the same studs of the plate as in the pictures.",
}
COLORS = {"red": (0.8, 0.05, 0.05, 1), "blue": (0.05, 0.2, 0.8, 1), "green": (0.05, 0.5, 0.15, 1), "yellow": (0.95, 0.75, 0.05, 1)}
STUD, HEIGHT = 0.016, 0.0192
PLATE_STUDS, PLATE_HEIGHT = 12, 0.006
PLATE = np.array([0.0, -0.18])
PLATE_CORNER = PLATE - PLATE_STUDS * STUD / 2
EXAMPLE = np.array([0.17, 0.1])
PICTURE = np.array([0.25, -0.18])
AWAY = 30
LOOSE = {7: 10}
LAYERS = [4, 3, 3]
LOOSE_LOW, LOOSE_HIGH, LOOSE_GAP = [-0.13, -0.02], {7: [0.2, 0.22]}, 0.088
SNAP_DISTANCE, SNAP_DEGREES, SNAP_HEIGHT = 0.005, 10, 0.004
LIFTED = 0.05
CAMERAS = ["agentview", "robot0_eye_in_hand"]
MAX_MOVE_STEPS, GRIPPER_STEPS = 150, 15


def wrap(angle, period):
    return (angle + period / 2) % period - period / 2


def size(brick):
    return np.array([4, 2] if brick["along"] == "x" else [2, 4])


def center(brick):
    return np.array([brick["x"], brick["y"]]) + size(brick) / 2


def cells(brick):
    width, depth = size(brick)
    return {(brick["x"] + i, brick["y"] + j) for i in range(width) for j in range(depth)}


def middle(tower):
    corners = np.array([cell for brick in tower for cell in cells(brick)])
    return (corners.min(0) + corners.max(0) + 1) / 2


def sample_tower(rng):
    x, y = rng.integers(3, PLATE_STUDS - 5, 2)
    tower = [{"color": str(rng.choice(list(COLORS))), "x": int(x), "y": int(y), "along": str(rng.choice(["x", "y"]))}]
    for _ in range(2):
        below = tower[-1]
        color = str(rng.choice([c for c in COLORS if c != below["color"]]))
        options = [{"color": color, "x": below["x"] + i, "y": below["y"] + j, "along": along} for along in "xy" for i in range(-4, 5) for j in range(-4, 5)]
        options = [brick for brick in options if cells(brick) & cells(below)]
        tower.append(options[rng.integers(len(options))])
    return tower


def finger_cells(brick):
    x, y = brick["x"], brick["y"]
    return {(x + i, y + j) for i in (1, 2) for j in (-2, -1, 2, 3)} if brick["along"] == "x" else {(x + i, y + j) for i in (-2, -1, 2, 3) for j in (1, 2)}


def sample_build(rng):
    build = []
    for layer, count in enumerate(LAYERS):
        for _ in range(count):
            options = []
            for along in "xy":
                for x in range(PLATE_STUDS):
                    for y in range(PLATE_STUDS):
                        brick = {"x": x, "y": y, "along": along, "layer": layer}
                        on_plate = all(0 <= c < PLATE_STUDS for cell in cells(brick) for c in cell)
                        below = [other["layer"] for other in build if cells(other) & cells(brick)]
                        room = all(not finger_cells(brick) & cells(other) for other in build if other["layer"] >= layer)
                        if on_plate and room and max(below, default=-1) == layer - 1:
                            options.append(brick)
            if not options:
                return sample_build(rng)
            build.append({"color": str(rng.choice(list(COLORS))), **options[rng.integers(len(options))]})
    return build


class Scene(Lift):
    def __init__(self, loose, fixed, **options):
        self.counts = loose, fixed
        super().__init__(**options)

    def _load_model(self):
        super()._load_model()
        self.loose = [self.brick(f"loose{i}", "default") for i in range(self.counts[0])]
        self.fixed = [self.brick(f"fixed{i}", None) for i in range(self.counts[1])]
        self.model = ManipulationTask(self.model.mujoco_arena, [r.robot_model for r in self.robots], [self.cube, *self.loose, *self.fixed])
        self.placement_initializer.reset()
        self.placement_initializer.add_objects(self.cube)
        world, table, half = self.model.worldbody, self.table_offset[2], PLATE_STUDS * STUD / 2
        world.append(new_element("geom", "plate", type="box", size=[half, half, PLATE_HEIGHT / 2], pos=[*PLATE, table + PLATE_HEIGHT / 2], rgba=[0.55, 0.55, 0.55, 1], group="1"))
        for i in range(PLATE_STUDS):
            for j in range(PLATE_STUDS):
                x, y = PLATE_CORNER + (np.array([i, j]) + 0.5) * STUD
                world.append(new_element("geom", f"plate_stud{i}_{j}", type="cylinder", size=[0.0048, 0.001], pos=[x, y, table + PLATE_HEIGHT + 0.001], rgba=[0.62, 0.62, 0.62, 1],
                                         contype="0", conaffinity="0", group="1"))
        for brick in self.loose:
            self.model.equality.append(new_element("weld", brick.name + "_weld", body1=brick.root_body, active="false", solref=[0.005, 1]))

    def brick(self, name, joints):
        brick = BoxObject(name=name, size=[2 * STUD - 0.0002, STUD - 0.0002, HEIGHT / 2], rgba=[1, 1, 1, 1], density=400, friction=[1.5, 0.01, 0.001], joints=joints)
        for i in range(8):
            brick._obj.append(new_element("geom", f"{name}_stud{i}", type="cylinder", size=[0.0048, 0.002], pos=[(i % 4 - 1.5) * STUD, (i // 4 - 0.5) * STUD, HEIGHT / 2 + 0.002],
                                          rgba=[1, 1, 1, 1], contype="0", conaffinity="0", group="1", mass="0"))
        return brick


class Env:
    def __init__(self, level, seed):
        self.level = level
        rng = np.random.default_rng(seed)
        self.tower = sample_build(rng) if level == 7 else [{**brick, "layer": layer} for layer, brick in enumerate(sample_tower(rng))]
        loose, high = LOOSE.get(level, 5), LOOSE_HIGH.get(level, [0.04, 0.25])
        spots = []
        while len(spots) < loose:
            tries = 0
            spots = []
            while len(spots) < loose and tries < 500:
                spot = rng.uniform(LOOSE_LOW, high)
                tries += 1
                if all(np.linalg.norm(spot - other) > LOOSE_GAP for other in spots):
                    spots.append(spot)
        yaws = rng.uniform(-90, 90, loose)
        if level <= 4:
            self.tower = self.tower[:2]
            others = [c for c in COLORS if c != self.tower[1]["color"]]
            self.colors = [self.tower[1]["color"], *rng.choice(others, loose - 1)]
        else:
            self.colors = [*[brick["color"] for brick in self.tower], *rng.choice(list(COLORS), loose - len(self.tower))]
        self.colors = [str(c) for c in rng.permutation(self.colors)]
        old, new = self.tower[:2]
        dx, dy = (center(new) - center(old)).astype(int)
        self.task = LEVELS[level].format(new=new["color"], old=old["color"], along=new["along"], dx=dx, dy=dy)

        still = UniformRandomSampler("still", x_range=[0, 0], y_range=[0, 0], ensure_object_boundary_in_range=False, reference_pos=(0, 0, 0.8), rng=np.random.default_rng(seed))
        self.scene = Scene(loose, max(3, len(self.tower)), robots="Panda", has_renderer=False, has_offscreen_renderer=True, use_camera_obs=False, ignore_done=True, seed=seed, placement_initializer=still)
        self.obs = self.scene.reset()
        self.table = self.scene.table_offset[2]
        self.data.set_joint_qpos(self.scene.cube.joints[0], [AWAY, 0, 0.2, 1, 0, 0, 0])
        for brick, color, spot, yaw in zip(self.scene.loose, self.colors, spots, yaws):
            half = np.radians(yaw) / 2
            self.data.set_joint_qpos(brick.joints[0], [*spot, self.table + HEIGHT / 2 + 0.001, np.cos(half), 0, 0, np.sin(half)])
            self.paint(brick, color)
        self.pictures = [self.picture(self.tower[:n]) for n in {4: [1, 2], 5: [1, 2, 3], 7: range(1, 11)}.get(level, [])]
        self.show([], PICTURE, 0)
        self.attached, self.locked = [], set()
        if level in (3, 4):
            self.show(self.tower[:1], PLATE_CORNER, PLATE_HEIGHT)
            self.attached = [old]
        if level == 6:
            self.show(self.tower, EXAMPLE - middle(self.tower) * STUD, 0)
        self.gripper = "open"
        self.home, self.turn = self.obs["robot0_eef_quat"].copy(), 0.0
        self.zero = self.fingers()
        self.quat = self.home
        for _ in range(GRIPPER_STEPS):
            self.tick(self.obs["robot0_eef_pos"])

    @property
    def model(self):
        return self.scene.sim.model

    @property
    def data(self):
        return self.scene.sim.data

    def paint(self, brick, color):
        body = self.model._model.body(brick.root_body)
        for geom in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]):
            if self.model.geom_group[geom] == 1:
                self.model.geom_matid[geom] = -1
                self.model.geom_rgba[geom] = COLORS[color]

    def show(self, tower, corner, base):
        for i, brick in enumerate(self.scene.fixed):
            body = self.model.body_name2id(brick.root_body)
            self.model.body_pos[body] = [AWAY, i, 0.2]
            if i < len(tower):
                half = np.pi / 4 * (tower[i]["along"] == "y")
                self.model.body_pos[body] = [*(corner + center(tower[i]) * STUD), self.table + base + HEIGHT * (tower[i]["layer"] + 0.5)]
                self.model.body_quat[body] = [np.cos(half), 0, 0, np.sin(half)]
                self.paint(brick, tower[i]["color"])
        self.scene.sim.forward()

    def picture(self, tower):
        spot, field, base = PICTURE, 20, self.model.body_name2id("robot0_base")
        if self.level == 7:
            spot, field = PLATE, 18
            self.model.body_pos[base][0] -= AWAY
        self.show(tower, PLATE_CORNER if self.level == 7 else spot - middle(self.tower) * STUD, PLATE_HEIGHT if self.level == 7 else 0)
        camera = self.model.camera_name2id(CAMERAS[0])
        saved = self.model.cam_pos[camera].copy(), self.model.cam_quat[camera].copy(), self.model.cam_fovy[camera]
        self.model.cam_pos[camera] = [*spot, self.table + 0.7]
        self.model.cam_quat[camera] = [np.sqrt(0.5), 0, 0, np.sqrt(0.5)]
        self.model.cam_fovy[camera] = field
        diffuse, specular = self.model.light_diffuse.copy(), self.model.light_specular.copy()
        self.model.light_diffuse[:], self.model.light_specular[:] = 0.6 * diffuse, 0
        self.scene.sim.forward()
        image = self.render(CAMERAS[0], 1024)
        self.model.cam_pos[camera], self.model.cam_quat[camera], self.model.cam_fovy[camera] = saved
        self.model.light_diffuse[:], self.model.light_specular[:] = diffuse, specular
        if self.level == 7:
            self.model.body_pos[base][0] += AWAY
        return image

    def render(self, camera, pixels):
        return Image.fromarray(np.ascontiguousarray(self.scene.sim.render(camera_name=camera, width=pixels, height=pixels)[::-1]))

    def images(self, pixels):
        return [self.render(camera, pixels) for camera in CAMERAS]

    def fingers(self):
        across = T.quat2mat(self.obs["robot0_eef_quat"])[:, 1]
        return np.arctan2(across[1], across[0])

    def tool(self):
        return self.obs["robot0_eef_pos"] - [0, 0, self.table]

    def yaw(self):
        return wrap(self.fingers() - self.zero - self.turn, 2 * np.pi) + self.turn

    def width(self):
        return np.abs(self.obs["robot0_gripper_qpos"]).sum()

    def pose(self, i):
        body = self.model.body_name2id(self.scene.loose[i].root_body)
        rotation = self.data.body_xmat[body].reshape(3, 3)
        return self.data.body_xpos[body] - [0, 0, self.table], np.degrees(np.arctan2(rotation[1, 0], rotation[0, 0])), rotation[2, 2]

    def tick(self, target):
        speed = 0.5 if self.gripper == "close" else 1
        move = speed * np.clip((target - self.obs["robot0_eef_pos"]) / 0.05, -1, 1)
        spin = np.clip(self.turn_error() / 0.5, -1, 1)
        self.obs, *_ = self.scene.step(np.array([*move, *spin, 1 if self.gripper == "close" else -1]))

    def turn_error(self):
        return T.quat2axisangle(T.quat_multiply(self.quat, T.quat_inverse(self.obs["robot0_eef_quat"])))

    def act(self, delta, turn, width):
        start = self.obs["robot0_eef_pos"].copy()
        target = np.clip(start + delta, [-0.35, -0.4, self.table + 0.005], [0.35, 0.4, self.table + 0.45])
        way, final_turn, error = start, np.clip(self.turn + turn, -2, 2), 0
        for step in range(MAX_MOVE_STEPS):
            way = way + (target - way) * min(1, 0.02 / max(np.linalg.norm(target - way), 1e-9))
            if error < 0.4:
                self.turn += np.clip(final_turn - self.turn, -0.09, 0.09)
            self.quat = T.quat_multiply(T.axisangle2quat(np.array([0, 0, self.turn])), self.home)
            error = np.linalg.norm(self.turn_error())
            if step > 3 and np.linalg.norm(target - self.obs["robot0_eef_pos"]) < 0.0015 and self.turn == final_turn and error < 0.02:
                break
            self.tick(way)
        gripper = "open" if width > 0 else "close" if width < 0 else self.gripper
        if gripper != self.gripper:
            if gripper == "open":
                self.attach()
            self.gripper = gripper
            for _ in range(GRIPPER_STEPS):
                self.tick(target)
        if self.gripper == "open":
            self.attach()

    def attach(self):
        for i, brick in enumerate(self.scene.loose):
            position, yaw, up = self.pose(i)
            level = (position[2] - PLATE_HEIGHT) / HEIGHT - 0.5
            layer = round(level)
            if i in self.locked or up < 0.99 or layer < 0 or abs(level - layer) * HEIGHT > SNAP_HEIGHT or abs(wrap(yaw, 90)) > SNAP_DEGREES:
                continue
            along = "x" if abs(wrap(yaw, 180)) < 45 else "y"
            corner = (position[:2] - PLATE_CORNER) / STUD - size({"along": along}) / 2
            x, y = np.round(corner).astype(int)
            placed = {"color": self.colors[i], "x": int(x), "y": int(y), "along": along, "layer": layer}
            on_plate = all(0 <= c < PLATE_STUDS for cell in cells(placed) for c in cell)
            on_brick = any(below["layer"] == layer - 1 and cells(below) & cells(placed) for below in self.attached)
            if np.abs(corner - [x, y]).max() * STUD > SNAP_DISTANCE or not (on_plate if layer == 0 else on_brick):
                continue
            weld, half = self.model._model.equality(brick.name + "_weld").id, np.pi / 4 * (along == "y")
            position = np.array([*(PLATE_CORNER + center(placed) * STUD), self.table + PLATE_HEIGHT + HEIGHT * (layer + 0.5)])
            w, z = np.cos(half), np.sin(half)
            self.model._model.eq_data[weld] = [0, 0, 0, *(-position @ T.quat2mat(np.array([0, 0, z, w]))), w, 0, 0, -z, 1]
            self.data._data.eq_active[weld] = 1
            self.data.set_joint_qpos(brick.joints[0], [*position, w, 0, 0, z])
            self.data.set_joint_qvel(brick.joints[0], np.zeros(6))
            self.scene.sim.forward()
            self.attached.append(placed)
            self.locked.add(i)

    def correct(self):
        if self.level == 7:
            return sum(placed in self.tower for placed in self.attached)
        shift = lambda brick, first: (brick["color"], brick["along"], brick["x"] - first["x"], brick["y"] - first["y"])
        count = 0
        for layer, (placed, wanted) in enumerate(zip(self.attached, self.tower)):
            if placed["layer"] != layer or shift(placed, self.attached[0]) != shift(wanted, self.tower[0]):
                break
            count += 1
        return count

    def target(self):
        return self.colors.index(self.tower[1]["color"])

    def result(self):
        if self.level == 1:
            return "success" if self.pose(self.target())[0][2] > LIFTED else None
        if self.level == 2:
            return "success" if self.target() in self.locked else None
        if self.correct() < len(self.attached):
            return "wrong brick"
        return "success" if len(self.attached) == len(self.tower) else None

    def close(self):
        self.scene.close()
