import os

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco
import numpy as np
from PIL import Image

from robot import SIDES, SPACING, Robot, add_arms

LEVELS = {
    1: "Lift the {new} brick off the table.",
    2: "Attach the {new} brick to the gray plate. Any position on the plate is right.",
    3: "Attach the {new} brick on top of the {old} brick that is on the gray plate. The long side of the {new} brick must be along {along}. "
       "The center of the {new} brick must be {dx:+d} studs in x and {dy:+d} studs in y from the center of the {old} brick.",
    4: "The first two pictures show a build from straight above, before and after one brick was added. +x points toward the top of these pictures and +y toward their left. "
       "The build on the gray plate now looks like the first picture. Attach the same brick in the same place, so that it looks like the second picture.",
    5: "The first three pictures show a build from straight above, after step 1, step 2 and step 3. Each step adds one brick on top. +x points toward the top of these pictures and +y toward their left. "
       "Make the same build on the gray plate, in the same order. The build may stand anywhere on the plate, but do not turn it.",
    6: "An example tower of three bricks stands on the table, on the far side of the gray plate. Make the same tower on the gray plate, with the same colors, order, directions and stud offsets. "
       "The copy may stand anywhere on the plate, but do not turn it. Do not touch the example tower.",
    7: "The first ten pictures show a build on the gray plate from straight above, after each of its 10 steps. Each step adds one brick. +x points toward the top of these pictures and +y toward their left. "
       "Make the same build on the gray plate. Each brick must be on exactly the same studs of the plate as in the pictures.",
}
PARTS = """- Each brick has 2x4 studs and is 6.4 cm long, 3.2 cm wide and 1.9 cm high. The loose bricks lie flat on the table.
- A brick attaches when you open the gripper while the brick rests on studs, less than 0.5 cm from a stud position and less than 10 degrees off. An attached brick cannot be removed."""
COLORS = {"red": (0.8, 0.05, 0.05, 1), "blue": (0.05, 0.2, 0.8, 1), "green": (0.05, 0.5, 0.15, 1), "yellow": (0.95, 0.75, 0.05, 1)}
STUD, HEIGHT = 0.016, 0.0192
PLATE_STUDS, PLATE_HEIGHT = 12, 0.006
TABLE = -0.12
PLATE = np.array([0.28, 0.0])
PLATE_CORNER = PLATE - PLATE_STUDS * STUD / 2
EXAMPLE = np.array([0.47, 0.0])
AWAY = 30
LOOSE = {7: 10}
LAYERS = [4, 3, 3]
LOOSE_LOW, LOOSE_HIGH, LOOSE_GAP = [0.22, 0.16], [0.45, 0.36], 0.088
SNAP_DISTANCE, SNAP_DEGREES, SNAP_HEIGHT = 0.005, 10, 0.004
LIFTED = 0.05
HEAD, HEAD_ANGLE, HEAD_FIELD = [0.1, 0, 0.6], 20, 55
PICTURE_HEIGHT, PICTURE_FIELD = 0.58, 18
CAMERAS = ["head", "left_wrist_cam", "right_wrist_cam"]
ROBOT_GROUP = 2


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


def add_brick(spec, name, free):
    brick = spec.worldbody.add_body(name=name)
    if free:
        brick.add_freejoint(name=name)
        spec.add_equality(name=name, type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=name, active=False, solref=[0.005, 1])
    brick.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[2 * STUD - 0.0002, STUD - 0.0002, HEIGHT / 2], density=400, friction=[1.5, 0.01, 0.001])
    for i in range(8):
        add_stud(brick, [(i % 4 - 1.5) * STUD, (i // 4 - 0.5) * STUD, HEIGHT / 2 + 0.002], 0.002)


def add_stud(body, position, half, color=(1, 1, 1, 1), quat=(1, 0, 0, 0)):
    body.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.0048, half, 0], pos=position, quat=quat, rgba=color, contype=0, conaffinity=0, mass=0)


def make_world():
    spec = mujoco.MjSpec()
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.tolerance = 1e-12
    spec.visual.global_.offwidth = spec.visual.global_.offheight = 1024
    spec.stat.extent, spec.stat.center = 1, [0.3, 0, 0]
    spec.visual.headlight.ambient, spec.visual.headlight.diffuse, spec.visual.headlight.specular = [0.4] * 3, [0.3] * 3, [0] * 3
    world = spec.worldbody
    world.add_light(pos=[0.2, 0.6, 1.5], dir=[0.1, -0.35, -1], type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, diffuse=[0.5] * 3, specular=[0] * 3)
    world.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.5, 0.7, 0.02], pos=[0.3, 0, TABLE - 0.02], rgba=[0.85, 0.8, 0.72, 1])
    half = PLATE_STUDS * STUD / 2
    # The plate continues down into the table, because the contact solver lets a part pass through a thin box.
    world.add_geom(name="plate", type=mujoco.mjtGeom.mjGEOM_BOX, size=[half, half, 0.03], pos=[*PLATE, TABLE + PLATE_HEIGHT - 0.03], rgba=[0.55, 0.55, 0.55, 1])
    for i in range(PLATE_STUDS):
        for j in range(PLATE_STUDS):
            add_stud(world, [*(PLATE_CORNER + (np.array([i, j]) + 0.5) * STUD), TABLE + PLATE_HEIGHT + 0.001], 0.001, [0.62, 0.62, 0.62, 1])
    angle, down = np.radians(HEAD_ANGLE), np.sqrt(0.5)
    turned = np.zeros(4)
    mujoco.mju_mulQuat(turned, np.array([down, 0, 0, -down]), np.array([np.cos(angle / 2), np.sin(angle / 2), 0, 0]))
    world.add_camera(name="head", pos=HEAD, quat=turned, fovy=HEAD_FIELD)
    world.add_camera(name="picture", pos=[*PLATE, PICTURE_HEIGHT], quat=[down, 0, 0, -down], fovy=PICTURE_FIELD)
    for sign in SIDES.values():
        world.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.05, 0.05, -TABLE / 2 - 0.001], pos=[0, sign * SPACING / 2, TABLE / 2], rgba=[0.3, 0.3, 0.3, 1], group=ROBOT_GROUP)
    add_arms(spec)
    return spec


def make_scene(loose, fixed):
    spec = make_world()
    for i in range(loose):
        add_brick(spec, f"loose{i}", True)
    for i in range(fixed):
        add_brick(spec, f"fixed{i}", False)
    return spec.compile()


class Env:
    parts = PARTS

    def __init__(self, level, seed):
        self.level = level
        rng = np.random.default_rng(seed)
        self.tower = sample_build(rng) if level == 7 else [{**brick, "layer": layer} for layer, brick in enumerate(sample_tower(rng))]
        loose, spots = LOOSE.get(level, 5), []
        while len(spots) < loose:
            spot = rng.uniform(LOOSE_LOW, LOOSE_HIGH) * [1, rng.choice([-1, 1])]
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

        self.fixed = max(3, len(self.tower))
        self.model = make_scene(loose, self.fixed)
        self.data = mujoco.MjData(self.model)
        self.renderers = {}
        for i, (color, spot, yaw) in enumerate(zip(self.colors, spots, np.radians(yaws))):
            self.data.joint(f"loose{i}").qpos = [*spot, TABLE + HEIGHT / 2 + 0.001, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
            self.paint(f"loose{i}", color)
        self.robot = Robot(self.model, self.data)
        shift = 0 if level == 7 else np.array([PLATE_STUDS, PLATE_STUDS]) / 2 - middle(self.tower)
        self.pictures = [self.picture(self.tower[:n], shift) for n in {4: [1, 2], 5: [1, 2, 3], 7: range(1, 11)}.get(level, [])]
        self.show([], PLATE_CORNER, 0)
        self.attached, self.locked = [], set()
        if level in (3, 4):
            self.show(self.tower[:1], PLATE_CORNER, PLATE_HEIGHT)
            self.attached = [old]
        if level == 6:
            self.show(self.tower, EXAMPLE - middle(self.tower) * STUD, 0)
        self.robot.hold(200)

    def paint(self, name, color):
        body = self.model.body(name)
        self.model.geom_rgba[body.geomadr[0]:body.geomadr[0] + body.geomnum[0]] = COLORS[color]

    def show(self, tower, corner, base):
        for i in range(self.fixed):
            body = self.model.body(f"fixed{i}")
            body.pos = [AWAY, i, 0.2]
            if i < len(tower):
                half = np.pi / 4 * (tower[i]["along"] == "y")
                body.pos = [*(corner + center(tower[i]) * STUD), TABLE + base + HEIGHT * (tower[i]["layer"] + 0.5)]
                body.quat = [np.cos(half), 0, 0, np.sin(half)]
                self.paint(f"fixed{i}", tower[i]["color"])
        mujoco.mj_forward(self.model, self.data)

    def picture(self, tower, shift):
        self.show(tower, PLATE_CORNER + shift * STUD, PLATE_HEIGHT)
        return self.render("picture", 1024, 1024, robot=False)

    def render(self, camera, width, height, robot=True):
        if (width, height) not in self.renderers:
            self.renderers[width, height] = mujoco.Renderer(self.model, height, width)
        options = mujoco.MjvOption()
        options.geomgroup[ROBOT_GROUP] = robot
        self.renderers[width, height].update_scene(self.data, camera, options)
        return Image.fromarray(self.renderers[width, height].render())

    def images(self, width, height):
        return [self.render(camera, width, height) for camera in CAMERAS]

    def pose(self, i):
        body = self.data.body(f"loose{i}")
        rotation = body.xmat.reshape(3, 3)
        return body.xpos.copy(), np.degrees(np.arctan2(rotation[1, 0], rotation[0, 0])), rotation[2, 2]

    def act(self, deltas, changes):
        problem = self.robot.move(deltas)
        if not problem and any(changes.values()):
            self.robot.closed -= {side for side in SIDES if changes[side] > 0}
            self.attach(self.robot.held())
            self.robot.grip(changes)
        self.attach(self.robot.held())
        return problem

    def attach(self, held):
        for i in range(len(self.colors)):
            position, yaw, up = self.pose(i)
            level = (position[2] - TABLE - PLATE_HEIGHT) / HEIGHT - 0.5
            layer = round(level)
            if i in self.locked or self.model.body(f"loose{i}").id in held or up < 0.99 or layer < 0 or abs(level - layer) * HEIGHT > SNAP_HEIGHT or abs(wrap(yaw, 90)) > SNAP_DEGREES:
                continue
            along = "x" if abs(wrap(yaw, 180)) < 45 else "y"
            corner = (position[:2] - PLATE_CORNER) / STUD - size({"along": along}) / 2
            x, y = np.round(corner).astype(int)
            placed = {"color": self.colors[i], "x": int(x), "y": int(y), "along": along, "layer": layer}
            on_plate = all(0 <= c < PLATE_STUDS for cell in cells(placed) for c in cell)
            on_brick = any(below["layer"] == layer - 1 and cells(below) & cells(placed) for below in self.attached)
            if np.abs(corner - [x, y]).max() * STUD > SNAP_DISTANCE or not (on_plate if layer == 0 else on_brick):
                continue
            weld, joint, half = self.model.equality(f"loose{i}").id, self.data.joint(f"loose{i}"), np.pi / 4 * (along == "y")
            position, quat = np.array([*(PLATE_CORNER + center(placed) * STUD), TABLE + PLATE_HEIGHT + HEIGHT * (layer + 0.5)]), [np.cos(half), 0, 0, np.sin(half)]
            back, turned = np.zeros(4), np.zeros(3)
            mujoco.mju_negQuat(back, quat)
            mujoco.mju_rotVecQuat(turned, -position, back)
            self.model.eq_data[weld] = [0, 0, 0, *turned, *back, 1]
            self.data.eq_active[weld] = 1
            joint.qpos, joint.qvel = [*position, *quat], 0
            mujoco.mj_forward(self.model, self.data)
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
            return "success" if self.pose(self.target())[0][2] > TABLE + LIFTED else None
        if self.level == 2:
            return "success" if self.target() in self.locked else None
        if self.correct() < len(self.attached):
            return "wrong brick"
        return "success" if len(self.attached) == len(self.tower) else None

    def close(self):
        for renderer in self.renderers.values():
            renderer.close()
