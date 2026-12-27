import itertools
import json
import os
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco
import numpy as np
from PIL import Image

from env import AWAY, PLATE, PLATE_CORNER, PLATE_HEIGHT, PLATE_STUDS, SNAP_DEGREES, SNAP_DISTANCE, STUD, TABLE, Env, add_stud, make_world
from robot import Robot

DESIGN = json.loads(Path(__file__).with_name("serpent.json").read_text())
TYPES, GOAL = DESIGN["types"], DESIGN["parts"]
BAGS = [9, 9, 9, 12, 8, 7, 8]
BASE = [4, 6, 0]
COLORS = {"Dark Green": (0.05, 0.4, 0.15), "Sand Green": (0.55, 0.75, 0.6), "Tan": (0.85, 0.72, 0.45), "Pearl Gold": (0.8, 0.55, 0.1), "White": (0.95, 0.95, 0.95), "Yellow": (0.95, 0.8, 0.05), "Dark Red": (0.5, 0.05, 0.08)}
TASK = ("Build the part of a sea serpent that the pictures show, on the gray plate. Each picture shows one step, which adds one part. The new part has its full color and the older parts are pale. "
        "Each picture has three views: from straight above (+x points up, +y points left), from the near right corner, and from the far left corner. "
        "Each part must be on exactly the same studs as in the pictures. You may join parts in another order, on the table or in the air, before you attach them to the build.\n\nThe steps are:\n{steps}")
PARTS = """- A brick is 1.9 cm high. A plate and a tile are 0.6 cm high. The loose parts lie on the table.
- A part joins when you open the gripper that holds it while its studs fit another part, less than 0.5 cm from the exact position and less than 10 degrees off. It joins to the plate, to the build, or to any other part, also to one on the table or in the other gripper. Joined parts cannot be separated."""
TURNS = [turn for order in itertools.permutations(range(3)) for signs in itertools.product([1, -1], repeat=3) if np.linalg.det(turn := np.eye(3)[list(order)] * signs) > 0]
EXTENT = {name: np.array([np.min(np.concatenate(kind["hulls"]), 0), np.max(np.concatenate(kind["hulls"]), 0)]) for name, kind in TYPES.items()}
GROUND = np.array([[x + 0.5, y + 0.5, 0, 0, 0, 1] for x in range(PLATE_STUDS) for y in range(PLATE_STUDS)])
VIEWS = {"right": (-130, -20), "left": (50, -20)}


def points(kind):
    kind = TYPES[kind]
    return np.array(kind["studs"]).reshape(-1, 6), np.array(kind["sockets"]).reshape(-1, 3)


def key(kind, color, turn, move):
    studs, sockets = points(kind)
    marks = np.concatenate([studs[:, :3], sockets, EXTENT[kind].mean(0, keepdims=True)]) @ turn.T + move
    return kind, color, frozenset(tuple(mark) for mark in (np.round(marks * 10) + 0.0).astype(int).tolist())


def quaternion(turn):
    quat = np.zeros(4)
    mujoco.mju_mat2Quat(quat, np.asarray(turn, float).ravel())
    return quat


class Serpent(Env):
    parts = PARTS

    def __init__(self, bags, seed):
        self.rng = np.random.default_rng(seed)
        self.goal = [{**part, "turn": np.array(part["rotation"]), "move": np.array(part["position"]) + BASE} for part in GOAL[:sum(BAGS[:bags])]]
        self.keys = [key(part["type"], part["color"], part["turn"], part["move"]) for part in self.goal]
        self.tower = [{name: part[name] for name in ("type", "color", "position", "rotation")} for part in self.goal]
        count = range(len(self.goal))
        self.task = TASK.format(steps="\n".join(f"{n}. {part['type']}, {part['color']}" for n, part in enumerate(self.goal, 1)))
        spec = make_world()
        for name, kind in TYPES.items():
            for n, hull in enumerate(kind["hulls"]):
                spec.add_mesh(name=f"{name}/{n}", uservert=(np.array(hull) * STUD).ravel(), inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_CONVEX)
        for i in count:
            for name, free in (("loose", True), ("fixed", False)):
                self.add_part(spec, f"{name}{i}", self.goal[i], free)
        for i in count:
            spec.add_equality(name=f"loose{i}", type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=f"loose{i}", name2="loose0" if i else "loose1", active=False, solref=[0.005, 1])
        self.model, self.renderers = spec.compile(), {}
        self.data = mujoco.MjData(self.model)
        self.robot = Robot(self.model, self.data)
        self.groups, self.bag, self.wrong = {i: {i: (np.eye(3), np.zeros(3))} for i in count}, 0, False
        self.fixed = {}
        for i in count:
            self.store(i)
        self.pictures = [self.step_picture(n) for n in count]
        for i in count:
            self.place_fixed(i, None)
        self.open_bag()
        self.robot.hold(200)

    def add_part(self, spec, name, part, free):
        kind, color = part["type"], COLORS[part["color"]]
        body = spec.worldbody.add_body(name=name, pos=[AWAY, 0, 0])
        if free:
            body.add_freejoint(name=name)
        for n in range(len(TYPES[kind]["hulls"])):
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"{kind}/{n}", density=400, friction=[1.5, 0.01, 0.001], priority=1, solref=[0.004, 1], rgba=[*color, 1])
        for stud in points(kind)[0]:
            add_stud(body, stud[:3] * STUD + stud[3:] * 0.002, 0.002, [*color, 1], quaternion(np.c_[np.cross(np.roll(stud[3:], 1), stud[3:]), np.roll(stud[3:], 1), stud[3:]]))

    def store(self, i):
        self.data.joint(f"loose{i}").qpos, self.data.joint(f"loose{i}").qvel = [AWAY, i, 1, 1, 0, 0, 0], 0
        self.model.body_gravcomp[self.model.body(f"loose{i}").id] = 1

    def place_fixed(self, i, pose, pale=0):
        body = self.model.body(f"fixed{i}")
        body.pos = [AWAY, i, 3] if pose is None else [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + pose[1] * STUD
        body.quat = [1, 0, 0, 0] if pose is None else quaternion(pose[0])
        color = np.array(COLORS[self.goal[i]["color"]])
        self.model.geom_rgba[body.geomadr[0]:body.geomadr[0] + body.geomnum[0], :3] = color + pale * (1 - color)

    def step_picture(self, step):
        for i, part in enumerate(self.goal[:step + 1]):
            self.place_fixed(i, (part["turn"], part["move"]), 0.6 * (i < step))
        mujoco.mj_forward(self.model, self.data)
        return self.collage(self.goal[step]["move"][2])

    def collage(self, height):
        spot = np.array([*PLATE, TABLE + 0.02 + height * STUD / 2])
        whole = Image.new("RGB", (1536, 512))
        whole.paste(self.render("picture", 512, 512, robot=False), (0, 0))
        for n, (azimuth, elevation) in enumerate(VIEWS.values(), 1):
            camera = mujoco.MjvCamera()
            camera.lookat, camera.distance, camera.azimuth, camera.elevation = spot, 0.24 + 0.6 * height * STUD, azimuth + 180, elevation
            whole.paste(self.render(camera, 512, 512, robot=False), (n * 512, 0))
        return whole

    def open_bag(self):
        first = sum(BAGS[:self.bag])
        spots, bag = [], range(first, first + BAGS[self.bag])
        for n, i in enumerate(bag):
            size = np.ptp(EXTENT[self.goal[i]["type"]], 0)
            radius = np.linalg.norm(size[:2]) * STUD / 2 + 0.012
            while True:
                spot = self.rng.uniform([0.17, 0.15], [0.44, 0.38]) * [1, 1 if n % 2 else -1]
                if all(np.linalg.norm(spot - other) > radius + space for other, space in spots):
                    break
            spots.append((spot, radius))
            yaw = self.rng.uniform(-np.pi / 2, np.pi / 2)
            self.data.joint(f"loose{i}").qpos = [*spot, TABLE + 0.002 - EXTENT[self.goal[i]["type"]][0, 2] * STUD, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
            self.data.joint(f"loose{i}").qvel = 0
            self.model.body_gravcomp[self.model.body(f"loose{i}").id] = 0
        self.bag += 1
        mujoco.mj_forward(self.model, self.data)

    def body_pose(self, i):
        body = self.data.body(f"loose{i}")
        return body.xmat.reshape(3, 3).copy(), (body.xpos - [*PLATE_CORNER, TABLE + PLATE_HEIGHT]) / STUD

    def fit(self, i, target):
        """The exact pose of loose part i in the frame of the target (another part, or None for the plate), if studs and sockets meet."""
        (turn, move), (studs, sockets) = self.body_pose(i), points(self.goal[i]["type"])
        if target is None:
            other, corner, other_studs, other_sockets = np.eye(3), np.zeros(3), GROUND, np.zeros((0, 3))
        elif target in self.fixed:
            (other, corner), (other_studs, other_sockets) = self.fixed[target], points(self.goal[target]["type"])
        else:
            (other, corner), (other_studs, other_sockets) = self.body_pose(target), points(self.goal[target]["type"])
        turn, move = other.T @ turn, other.T @ (move - corner)
        snapped = max(TURNS, key=lambda each: np.trace(each.T @ turn))
        if np.trace(snapped.T @ turn) < 1 + 2 * np.cos(np.radians(SNAP_DEGREES)):
            return None
        fits = [stud[:3] - snapped @ socket for stud in other_studs if stud[3:] @ snapped[:, 2] > 0.9 for socket in sockets]
        fits += [socket - snapped @ stud[:3] for stud in studs if (snapped @ stud[3:])[2] > 0.9 for socket in other_sockets]
        best = min(fits, key=lambda each: np.linalg.norm(each - move), default=None)
        return (np.linalg.norm(best - move) * STUD, snapped, best) if best is not None and np.linalg.norm(best - move) * STUD < SNAP_DISTANCE else None

    def group_of(self, i):
        return next(root for root, group in self.groups.items() if i in group)

    def join(self, released):
        for i in released:
            while i not in self.fixed:
                group = self.groups[self.group_of(i)]
                others = [j for j in range(sum(BAGS[:self.bag])) if j not in group and j not in self.fixed]
                fits = [(part, target, found) for part, target in itertools.product(group, [None, *self.fixed, *others]) if (found := self.fit(part, target))]
                if not fits:
                    break
                part, target, (_, turn, move) = min(fits, key=lambda fit: fit[2][0])
                self.connect(part, target, turn, move)

    def connect(self, part, target, turn, move):
        old_root = self.group_of(part)
        group = self.groups.pop(old_root)
        if target is None or target in self.fixed:
            frame, corner = self.fixed.get(target, (np.eye(3), np.zeros(3)))
            root = None
        else:
            root = self.group_of(target)
            frame, corner = self.groups[root][target]
        turn, move = frame @ turn, corner + frame @ move
        shift = turn @ group[part][0].T
        poses = {i: (shift @ each, move + shift @ (spot - group[part][1])) for i, (each, spot) in group.items()}
        if root is None:
            for i, pose in poses.items():
                self.fixed[i] = tuple(np.round(value, 3) for value in pose)
                self.data.eq_active[self.model.equality(f"loose{i}").id] = 0
                self.store(i)
                self.place_fixed(i, pose)
            self.wrong |= not all(self.key_of(i, self.fixed[i]) in self.keys for i in poses)
        else:
            self.groups[root].update(poses)
            base, corner = self.body_pose(root)
            for i, (turn, move) in poses.items():
                spot, quat = [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + (corner + base @ move) * STUD, quaternion(base @ turn)
                self.data.joint(f"loose{i}").qpos, self.data.joint(f"loose{i}").qvel = [*spot, *quat], self.data.joint(f"loose{root}").qvel
                weld = self.model.equality(f"loose{i}").id
                self.model.eq_obj1id[weld], self.model.eq_obj2id[weld] = self.model.body(f"loose{root}").id, self.model.body(f"loose{i}").id
                self.model.eq_data[weld] = [0, 0, 0, *(move * STUD), *quaternion(turn), 1]
                self.data.eq_active[weld] = 1
            self.wrong |= not self.possible(self.groups[root])
        mujoco.mj_forward(self.model, self.data)

    def key_of(self, i, pose):
        return key(self.goal[i]["type"], self.goal[i]["color"], *pose)

    def possible(self, group):
        """True if the group is a piece of the goal, for some position and direction."""
        first = next(iter(group))
        kind, color = self.goal[first]["type"], self.goal[first]["color"]
        middle = EXTENT[kind].mean(0)
        for part, turn in itertools.product(self.goal, TURNS):
            if (part["type"], part["color"]) == (kind, color):
                shift = turn @ group[first][0].T
                move = part["turn"] @ middle + part["move"] - shift @ (group[first][0] @ middle + group[first][1])
                if all(self.key_of(i, (shift @ each, shift @ spot + move)) in self.keys for i, (each, spot) in group.items()):
                    return True
        return False

    def touched(self, sides):
        pads = set().union(*(self.robot.pads[side] for side in sides))
        pairs = [set(pair) for pair in self.data.contact.geom.tolist() if set(pair) & pads]
        names = {self.model.body(self.model.geom_bodyid[geom]).name for pair in pairs for geom in pair - pads}
        return [int(name[5:]) for name in names if name.startswith("loose")]

    def act(self, deltas, changes):
        problem = self.robot.move(deltas)
        if not problem and any(changes.values()):
            released = self.touched([side for side in self.robot.closed if changes[side] > 0])
            self.join(released)
            self.robot.grip(changes)
            self.join(released)
            if self.bag < len(BAGS) and len(self.fixed) == sum(BAGS[:self.bag]) < len(self.goal):
                self.open_bag()
        return problem

    @property
    def attached(self):
        return [{"type": self.goal[i]["type"], "color": self.goal[i]["color"], "position": (move - BASE).tolist(), "rotation": turn.astype(int).tolist()} for i, (turn, move) in self.fixed.items()]

    def correct(self):
        return sum(self.key_of(i, pose) in self.keys for i, pose in self.fixed.items())

    def result(self):
        return "wrong position" if self.wrong else "success" if len(self.fixed) == len(self.goal) else None
