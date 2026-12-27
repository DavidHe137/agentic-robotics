import itertools
import json
import os
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco
import numpy as np
from PIL import Image

import shapes
from env import AWAY, PLATE, PLATE_CORNER, PLATE_HEIGHT, PLATE_STUDS, SNAP_DEGREES, SNAP_DISTANCE, STUD, TABLE, Env, add_stud, center, make_world, sample_build
from robot import SIDES, Robot
from studs import FRICTION, PRELOAD, Studs, hole_points

SETS = Path(__file__).with_name("sets")
BAGS = {"serpent": [9, 9, 9, 12, 8, 7, 8], "house": [6, 7, 7]}
BASES = {"serpent": [4, 6, 0]}
COLORS = {"Dark Green": (0.05, 0.4, 0.15), "Sand Green": (0.55, 0.75, 0.6), "Tan": (0.85, 0.72, 0.45), "Pearl Gold": (0.8, 0.55, 0.1), "White": (0.95, 0.95, 0.95), "Yellow": (0.95, 0.8, 0.05), "Dark Red": (0.5, 0.05, 0.08),
          "Black": (0.12, 0.12, 0.12), "Red": (0.8, 0.05, 0.05), "Blue": (0.05, 0.2, 0.8), "Green": (0.05, 0.5, 0.15)}
TASK = ("Build the model that the pictures show, on the gray plate. Each picture shows one step, which adds one part. The new part has its full color and the older parts are pale. "
        "Each picture has three views: from straight above (+x points up, +y points left), from the near right corner, and from the far left corner. "
        "Each part must be on exactly the same studs as in the pictures. You may join parts in another order, on the table or in the air, before you attach them to the build.\n\nThe steps are:\n{steps}")
PARTS = "- A brick is 1.9 cm high. A plate and a tile are 0.6 cm high. The loose parts lie on the table.\n"
SNAP = PARTS + """- A part joins when you open the gripper that holds it while its studs fit another part, less than 0.5 cm from the exact position and less than 10 degrees off. It joins to the plate, to the build, or to any other part, also to one on the table or in the other gripper. Joined parts cannot be separated."""
PRESS = PARTS + """- A part joins when you press it onto studs. It must be less than 0.25 cm from the exact position and less than 8 degrees off. To press, give a target 2 to 3 cm past the point of contact. The arm then stops when it cannot move further. A part that you only put down does not join. The fingertips must not touch the surface below, because they then take the force. You can also press on a part from above with a closed gripper.
- A part joins to the plate, to the build, or to any other part, also to one on the table or in the other gripper.
- A joined part comes off again when you hold it and pull it away from the studs, together with the parts that are on it. Open the gripper before you move away from a part that must stay. A part in a wrong position does not end the episode, so correct it."""
BREAK = "\n- The studs hold only a limited force, about 2 N for each stud. A push or a pull that is too strong breaks the build, also at a place that you do not touch."
REAL = [("less than 0.25 cm from the exact position and less than 8 degrees off", "less than about 0.03 cm from the exact position, because the studs have their real shape"),
        ("2 to 3 cm past", "4 to 5 cm past")]
REAL_DISTANCE, REAL_DEPTH = 0.0003, 0.0005  # with real studs, a part is joined when it is completely on the studs
PRESS_DISTANCE, PRESS_DEPTH, PRESS_DEGREES = 0.0025, 0.0015, 8
STUD_FORCE, LEAST_PULL, MOST_FORCE = 1.0, 4.0, 8.0
LEAST_WAY = 0.005
LAW_STEPS = 5  # the stud law uses the mean force of this number of steps
OVERLOADS = 3  # a connection comes apart after this number of solves in which it cannot carry the load
SMOOTH = 0.3  # weight of the newest force, because the contact forces of the gripper jump
SPRING = [0.004, 1], [0.95, 0.95, 0.001, 0.5, 2]  # about the stiffness of the studs of a 2 x 4 brick
CALM_STEPS = 50  # a part of the build that no arm touched for this time is fixed again
MOST_LOAD = 100.0  # N, an arm presses with less than this. A larger force is an error of one step, when a finger starts to touch a part.
LEAST_LOAD = 1.0  # N, a smaller force cannot break a build that stands
REAL_WEIGHT = 440 * 0.008 ** 3 * 9.81  # N for one cubic stud of a real part. The simulated parts are larger and heavier.
CHAMFER = 0.06
LEAST_INERTIA = 5e-6
TURNS = [turn for order in itertools.permutations(range(3)) for signs in itertools.product([1, -1], repeat=3) if np.linalg.det(turn := np.eye(3)[list(order)] * signs) > 0]
GROUND = np.array([[x + 0.5, y + 0.5, 0, 0, 0, 1] for x in range(PLATE_STUDS) for y in range(PLATE_STUDS)])
VIEWS = {"right": (-130, -20), "left": (50, -20)}


def quaternion(turn):
    quat = np.zeros(4)
    mujoco.mju_mat2Quat(quat, np.asarray(turn, float).ravel())
    return quat


def random_set(seed):
    kind = json.loads((SETS / "wall.json").read_text())["types"]["Brick 2 x 4"]
    bricks = sample_build(np.random.default_rng(seed))
    place = lambda brick: [*center(brick), 1.2 * brick["layer"]]
    turn = {"x": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "y": [[0, -1, 0], [1, 0, 0], [0, 0, 1]]}
    return {"types": {"Brick 2 x 4": kind}, "parts": [{"type": "Brick 2 x 4", "color": brick["color"].title(), "position": place(brick), "rotation": turn[brick["along"]]} for brick in bricks]}


def chamfer(hull):
    """Make the bottom edges of a part slant, so that a part slides in beside its neighbors, as the soft hand of a person does."""
    hull = np.array(hull)
    middle, bottom = (hull.min(0) + hull.max(0)) / 2, hull[:, 2] < 0.02
    low = hull[bottom].copy()
    raised = low + [0, 0, 0.15]
    low[:, :2] -= CHAMFER * np.sign(low[:, :2] - middle[:2])
    return np.concatenate([hull[~bottom], raised, low])


class Build(Env):
    def __init__(self, name, seed, bags=None, press=True, built=0, law=False, real=False):
        design = random_set(seed) if name == "random" else json.loads((SETS / f"{name}.json").read_text())
        self.rng, self.press, self.parts, self.law, self.real = np.random.default_rng(seed), press, (PRESS if press else SNAP) + BREAK * law, law, real
        for old, new in REAL * real:
            self.parts = self.parts.replace(old, new)
        self.types = design["types"]
        self.extent = {kind: np.array([np.min(np.concatenate(each["hulls"]), 0), np.max(np.concatenate(each["hulls"]), 0)]) for kind, each in self.types.items()}
        self.bags = BAGS.get(name, [len(design["parts"])])[:bags]
        self.goal = [{**part, "turn": np.array(part["rotation"]), "move": np.array(part["position"], float)} for part in design["parts"][:sum(self.bags)]]
        self.base = np.zeros(3) if name == "random" else np.array(BASES.get(name) or self.middle(), float)
        for part in self.goal:
            part["move"] = part["move"] + self.base
        self.keys = [self.key(part["type"], part["color"], part["turn"], part["move"]) for part in self.goal]
        self.tower = [{name: part[name] for name in ("type", "color", "position", "rotation")} for part in self.goal]
        count = range(len(self.goal))
        self.task = (f"The first {sum(self.bags[:built])} steps are complete at the start.\n\n" if built else "") + TASK.format(steps="\n".join(f"{n}. {part['type']}, {part['color']}" for n, part in enumerate(self.goal, 1)))
        spec = make_world()
        spec.option.enableflags |= mujoco.mjtEnableBit.mjENBL_MULTICCD  # without this, a loose part turns slowly on the table
        if press:
            spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
        for name, kind in self.types.items():
            for n, hull in enumerate(kind["hulls"]):
                shape = chamfer(hull) if press and n == 0 else np.array(hull)
                spec.add_mesh(name=f"{name}/{n}", uservert=(shape * STUD).ravel(), inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_CONVEX)
        if real:
            spec.add_mesh(name="stud", uservert=(shapes.stud() * STUD).ravel())
            for spot in GROUND[:, :3]:
                self.add_real_stud(spec.worldbody, [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + spot * STUD)
        for i in count:
            for name, free in (("loose", True), ("fixed", False)):
                self.add_part(spec, f"{name}{i}", self.goal[i], free, [AWAY, i, 1 if free else 3])
        for i in count:
            spec.add_equality(name=f"loose{i}", type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=f"loose{i}", name2="loose0" if i else "loose1", active=False, solref=[0.005, 1])
        self.model, self.renderers = spec.compile(), {}
        for i in count:  # the contact solver is not stable for a held part with less inertia than this
            body = self.model.body(f"loose{i}")
            body.inertia[:] = np.maximum(body.inertia, LEAST_INERTIA)
        self.data = mujoco.MjData(self.model)
        extent, middle = self.model.stat.extent, self.model.stat.center.copy()
        mujoco.mj_setConst(self.model, self.data)
        self.model.stat.extent, self.model.stat.center[:] = extent, middle  # the cameras clip the near objects with a larger extent
        self.robot = Robot(self.model, self.data)
        self.owner = {self.model.body(f"{name}{i}").id: (name, i) for name in ("loose", "fixed") for i in count}
        self.arm_bodies = {body for body in range(self.model.nbody) if self.model.body(body).name.startswith(tuple(SIDES))}
        self.studs, self.loads, self.loaded, self.studs_of, self.smooth, self.over, self.sprung = None, None, None, None, None, 0, {}
        self.fixed_part = np.full(self.model.nbody, -1)
        for i in count:
            self.fixed_part[self.model.body(f"fixed{i}").id] = i
        self.groups, self.bag, self.wrong, self.fixed, self.way, self.events = {i: {i: (np.eye(3), np.zeros(3))} for i in count}, 0, False, {}, {side: np.zeros(6) for side in SIDES}, []
        for i in count:
            self.store(i)
        self.pictures = [self.step_picture(n) for n in count]
        for i in count:
            self.place_fixed(i, None)
        for i in range(sum(self.bags[:built])):  # the sections that are complete at the start
            self.fixed[i] = self.goal[i]["turn"], self.goal[i]["move"]
            self.place_fixed(i, self.fixed[i])
        self.bag = built
        self.open_bag()
        self.robot.hold(200)
        self.robot.watch = self.watch if press else None

    def points(self, kind):
        return np.array(self.types[kind]["studs"]).reshape(-1, 6), np.array(self.types[kind]["sockets"]).reshape(-1, 3)

    def key(self, kind, color, turn, move):
        studs, sockets = self.points(kind)
        marks = np.concatenate([studs[:, :3], sockets, self.extent[kind].mean(0, keepdims=True)]) @ turn.T + move
        return kind, color, frozenset(tuple(mark) for mark in np.round(marks * 10).astype(int).tolist())

    def middle(self):
        """The shift that puts the lowest parts near the middle of the plate, on its studs."""
        spots = np.concatenate([self.points(part["type"])[1] @ part["turn"].T + part["move"] for part in self.goal if part["move"][2] < 0.01])[:, :2]
        shift = PLATE_STUDS / 2 - (spots.min(0) + spots.max(0)) / 2
        return [*(np.floor(spots[0] + shift) + 0.5 - spots[0]), 0]

    def add_part(self, spec, name, part, free, spot):
        kind, color = part["type"], COLORS[part["color"]]
        body = spec.worldbody.add_body(name=name, pos=spot)
        if free:
            body.add_freejoint(name=name)
        # The parts are 5 times heavier than real ones, because the contact solver lets a strong press push a lighter part through the plate.
        for n in range(len(self.types[kind]["hulls"])):
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"{kind}/{n}", density=2000, friction=[1.5, 0.01, 0.001], priority=2, solref=[0.004, 1], solimp=[0.98, 0.9995, 0.0005, 0.5, 2], rgba=[*color, 1])
        studs, sockets = self.points(kind)
        for each in studs:
            turn = quaternion(np.c_[np.cross(np.roll(each[3:], 1), each[3:]), np.roll(each[3:], 1), each[3:]])
            add_stud(body, each[:3] * STUD + each[3:] * 0.002, 0.002, [*color, 1], turn)
            if self.real:
                self.add_real_stud(body, each[:3] * STUD, turn)
        if self.real and free and len(sockets):
            walls, tubes = shapes.holes(sockets)
            pieces = [(mujoco.mjtGeom.mjGEOM_BOX, spot, [*half, shapes.DEPTH / 2]) for spot, half in walls] + [(mujoco.mjtGeom.mjGEOM_CYLINDER, spot, [radius, shapes.DEPTH / 2, 0]) for spot, radius in tubes.items()]
            for shape, spot, size in pieces:
                body.add_geom(type=shape, pos=np.array([*spot, shapes.DEPTH / 2]) * STUD, size=np.array(size) * STUD, mass=0, group=4, **shapes.HOLE)

    def add_real_stud(self, body, spot, turn=(1, 0, 0, 0)):
        body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname="stud", pos=spot, quat=turn, mass=0, group=4, **shapes.STUD)  # the cameras do not show group 4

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

    def lay_out(self, bag):
        spots = []
        for n, i in enumerate(sorted(bag, key=lambda i: -np.ptp(self.extent[self.goal[i]["type"]], 0)[:2].max())):
            radius = np.linalg.norm(np.ptp(self.extent[self.goal[i]["type"]], 0)[:2]) * STUD / 2 + 0.008
            for _ in range(500):
                spot = self.rng.uniform([0.15, 0.15], [0.45, 0.4]) * [1, 1 if n % 2 else -1]
                if all(np.linalg.norm(spot - other) > radius + space for _, other, space in spots) and abs(spot[1]) - radius > 0.1:
                    spots.append((i, spot, radius))
                    break
            else:
                return self.lay_out(bag)
        return spots

    def open_bag(self):
        first = sum(self.bags[:self.bag])
        for i, spot, _ in self.lay_out(range(first, first + self.bags[self.bag])):
            yaw = self.rng.uniform(-np.pi / 2, np.pi / 2)
            self.put_loose(i, [*spot, TABLE + 0.002 - self.extent[self.goal[i]["type"]][0, 2] * STUD], [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)])
        self.bag += 1
        mujoco.mj_forward(self.model, self.data)

    def put_loose(self, i, spot, quat, speed=0):
        joint = self.data.joint(f"loose{i}")
        joint.qpos, joint.qvel = [*spot, *quat], speed
        self.model.body_gravcomp[self.model.body(f"loose{i}").id] = 0

    def body_pose(self, i):
        body = self.data.body(f"loose{i}")
        return body.xmat.reshape(3, 3).copy(), (body.xpos - [*PLATE_CORNER, TABLE + PLATE_HEIGHT]) / STUD

    def pose_of(self, target):
        return (np.eye(3), np.zeros(3)) if target is None else self.fixed[target] if target in self.fixed else self.body_pose(target)

    def fit(self, i, target):
        """The exact pose of loose part i in the frame of the target (another part, or None for the plate) where the nearest stud and socket meet. Also the error in cm and degrees, the direction of the studs and the number of studs."""
        (turn, move), (studs, sockets) = self.body_pose(i), self.points(self.goal[i]["type"])
        (other, corner), (other_studs, other_sockets) = self.pose_of(target), (GROUND, np.zeros((0, 3))) if target is None else self.points(self.goal[target]["type"])
        turn, move = other.T @ turn, other.T @ (move - corner)
        snapped = max(TURNS, key=lambda each: np.trace(each.T @ turn))
        degrees = np.degrees(np.arccos(np.clip((np.trace(snapped.T @ turn) - 1) / 2, -1, 1)))
        below, above = other_studs[other_studs[:, 3:] @ snapped[:, 2] > 0.9, :3], studs[(studs[:, 3:] @ snapped.T)[:, 2] > 0.9, :3]
        fits = [((below[:, None] - sockets @ snapped.T).reshape(-1, 3), snapped[:, 2]), ((other_sockets[:, None] - above @ snapped.T).reshape(-1, 3), np.array([0, 0, -1.0]))]
        found = []
        for spots, axis in fits:
            if len(spots):
                best = spots[np.linalg.norm(spots - move, axis=1).argmin()]
                error = (best - move) * STUD
                deep = error @ axis
                found.append({"part": i, "target": target, "turn": snapped, "move": best, "aside": np.linalg.norm(error - deep * axis), "deep": abs(deep), "far": np.linalg.norm(error), "degrees": degrees,
                              "axis": other @ axis, "studs": int((np.linalg.norm(spots - best, axis=1) < 0.05).sum())})
        return min(found, key=lambda each: each["far"], default=None)

    def group_of(self, i):
        return next(root for root, group in self.groups.items() if i in group)

    def join(self, released):
        for i in released:
            while i not in self.fixed:
                group = self.groups[self.group_of(i)]
                others = [j for j in range(sum(self.bags[:self.bag])) if j not in group and j not in self.fixed]
                fits = [self.fit(part, target) for part, target in itertools.product(group, [None, *self.fixed, *others])]
                fits = [fit for fit in fits if fit and fit["far"] < SNAP_DISTANCE and fit["degrees"] < SNAP_DEGREES]
                if not fits:
                    break
                self.connect(min(fits, key=lambda fit: fit["far"]))

    def connect(self, fit):
        part, target, turn, move = fit["part"], fit["target"], fit["turn"], fit["move"]
        group = self.groups.pop(self.group_of(part))
        anchored = target is None or target in self.fixed
        frame, corner = self.pose_of(target) if anchored else self.groups[self.group_of(target)][target]
        turn, move = frame @ turn, corner + frame @ move
        shift = turn @ group[part][0].T
        poses = {i: (shift @ each, move + shift @ (spot - group[part][1])) for i, (each, spot) in group.items()}
        if anchored:
            self.studs = None
            for i, pose in poses.items():
                self.fixed[i] = tuple(np.round(value, 3) for value in pose)
                self.data.eq_active[self.model.equality(f"loose{i}").id] = 0
                if self.law:
                    self.spring(i)
                else:
                    self.store(i)
                    self.place_fixed(i, pose)
            right = all(self.key_of(i, self.fixed[i]) in self.keys for i in poses)
        else:
            root = self.group_of(target)
            frame, corner = self.body_pose(root)
            self.make_group({**self.groups.pop(root), **poses}, frame, corner)
            right = self.possible(self.groups[root])
        self.wrong |= not right
        mujoco.mj_forward(self.model, self.data)
        self.events.append({"event": "join", "parts": list(poses), "to": "plate" if target is None else target, "anchored": anchored, "right": right, "cm": round(100 * fit["far"], 3), "aside_cm": round(100 * fit["aside"], 3), "degrees": round(fit["degrees"], 1)})

    def make_group(self, poses, frame, corner):
        """Make one loose group of the parts. The poses are in a frame that is at the given place on the plate."""
        root = next(iter(poses))
        first, spot = poses[root]
        self.groups[root] = {i: (first.T @ turn, first.T @ (move - spot)) for i, (turn, move) in poses.items()}
        frame, corner = frame @ first, corner + frame @ spot
        for i, (turn, move) in self.groups[root].items():
            speed = self.data.joint(f"loose{root}").qvel.copy()
            self.put_loose(i, [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + (corner + frame @ move) * STUD, quaternion(frame @ turn), speed)
            weld = self.model.equality(f"loose{i}").id
            self.data.eq_active[weld] = i != root
            if i != root:
                self.model.eq_obj1id[weld], self.model.eq_obj2id[weld] = self.model.body(f"loose{root}").id, self.model.body(f"loose{i}").id
                self.model.eq_data[weld] = [0, 0, 0, *(move * STUD), *quaternion(turn), 1]

    def push(self, bodies, others):
        """The contact force in newtons that the other bodies put on these bodies, and the parts that they touch."""
        total, touched, force = np.zeros(3), set(), np.zeros(6)
        for n, contact in enumerate(self.data.contact):
            first, second = self.model.geom_bodyid[contact.geom1], self.model.geom_bodyid[contact.geom2]
            sign = 1 if second in bodies and others(first) else -1 if first in bodies and others(second) else 0
            if sign:
                mujoco.mj_contactForce(self.model, self.data, n, force)
                total += sign * contact.frame.reshape(3, 3).T @ force[:3]
                touched.add(first if sign > 0 else second)
        return total, touched

    def watch(self):
        if self.law:
            self.load()
        if not self.robot.closed:
            return
        for side in self.robot.closed:
            fingers = {self.model.geom_bodyid[pad] for pad in self.robot.pads[side]}
            held = {self.owner[self.model.geom_bodyid[geom]] for contact in self.data.contact for geom, pad in (contact.geom, contact.geom[::-1]) if pad in self.robot.pads[side] and self.model.geom_bodyid[geom] in self.owner}
            for name, part in held:
                if name == "loose" and part not in self.fixed and self.press_in(part) or not self.law and self.pull_off(name, part, side, fingers):
                    return

    def studs_between(self, poses, plate=True):
        """The rows of Studs for these parts. They have the numbers of their order in poses."""
        rows, order = [], {i: n for n, i in enumerate(poses)}
        tops = {i: (studs[:, :3] @ turn.T + move, studs[:, 3:] @ turn.T) for i, (turn, move) in poses.items() if len(studs := self.points(self.goal[i]["type"])[0])}
        spots = np.concatenate([top[0] for top in tops.values()] + [GROUND[:, :3]] * plate)
        axes = np.concatenate([top[1] for top in tops.values()] + [GROUND[:, 3:]] * plate)
        owner = np.concatenate([np.full(len(top[0]), order[i]) for i, top in tops.items()] + [np.full(len(GROUND), -1)] * plate)
        for i, (turn, move) in poses.items():
            sockets = self.points(self.goal[i]["type"])[1]
            for socket, sides in zip(sockets, hole_points(np.round(sockets[:, :2] - sockets[:1, :2]).astype(int).tolist())):
                spot = turn @ socket + move
                near = np.where((np.linalg.norm(spots - spot, axis=1) < 0.05) & (axes @ turn[:, 2] > 0.9) & (owner != order[i]))[0]
                if len(near):
                    rows.append((order[i], owner[near[0]], spot * STUD, turn[:, 2], np.c_[sides, np.zeros(len(sides))] @ turn.T))
        return rows

    def spring(self, i):
        """While an arm touches a part of the build, a spring holds the part at its place, as the plastic of real studs does."""
        weld, spot = self.model.equality(f"loose{i}").id, [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + self.fixed[i][1] * STUD
        self.sprung[i] = 0
        self.model.eq_obj1id[weld], self.model.eq_obj2id[weld] = 0, self.model.body(f"loose{i}").id
        self.model.eq_data[weld] = [0, 0, 0, *spot, *quaternion(self.fixed[i][0]), 1]
        self.model.eq_solref[weld], self.model.eq_solimp[weld] = SPRING
        self.data.eq_active[weld] = 1
        self.model.body_gravcomp[self.model.body(f"loose{i}").id] = 1

    def fix(self, i):
        """The end of spring: no arm touches the part."""
        self.free(i)
        self.store(i)
        self.place_fixed(i, self.fixed[i])

    def free(self, i):
        weld = self.model.equality(f"loose{i}").id
        del self.sprung[i]
        self.data.eq_active[weld] = 0
        self.model.eq_solref[weld], self.model.eq_solimp[weld] = [0.005, 1], [0.9, 0.95, 0.001, 0.5, 2]

    def load(self):
        """Give the forces on the build to the stud law, and separate the parts that come off."""
        if not self.fixed:
            return
        if self.loaded is None:
            self.loads, self.loaded = np.zeros((len(self.goal), 6)), 0
        self.loaded += 1
        part_of = self.fixed_part.copy()
        for i in self.sprung:
            part_of[self.model.body(f"loose{i}").id] = i
            self.sprung[i] += 1
        now, bodies = np.zeros((len(self.goal), 6)), self.model.geom_bodyid[self.data.contact.geom].reshape(-1, 2)
        parts, force = part_of[bodies], np.zeros(6)
        # a loose part counts only while an arm touches it, because a real part that falls has almost no weight
        touched = {self.owner[b][1] for pair in bodies.tolist() for a, b in (pair, pair[::-1]) if a in self.arm_bodies and self.owner.get(b, ("fixed",))[0] == "loose"}
        pushers = self.arm_bodies | {self.model.body(f"loose{i}").id for group in self.groups.values() if touched & set(group) for i in group}
        for n in np.where((parts >= 0).sum(1) == 1)[0]:  # not the contacts inside the build
            contact, side = self.data.contact[n], int(parts[n, 1] >= 0)
            part, other = parts[n, side], self.model.geom_bodyid[contact.geom[1 - side]]
            if part not in self.fixed or other not in pushers:
                continue
            mujoco.mj_contactForce(self.model, self.data, n, force)
            push = (2 * side - 1) * contact.frame.reshape(3, 3).T @ force[:3]
            now[part] += np.r_[push, np.cross(contact.pos - self.weight_center(part), push)]
            if part in self.sprung:
                self.sprung[part] = 0
            elif other in self.arm_bodies:
                self.put_loose(part, [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + self.fixed[part][1] * STUD, quaternion(self.fixed[part][0]))
                self.place_fixed(part, None)
                self.spring(part)
        self.loads += now * np.minimum(1, MOST_LOAD / np.maximum(np.linalg.norm(now[:, :3], axis=1), 1e-9))[:, None]
        if self.loaded < LAW_STEPS:
            return
        loads, self.loads, self.loaded = self.loads / LAW_STEPS, None, None
        for i in [i for i, calm in self.sprung.items() if calm > CALM_STEPS]:
            self.fix(i)
        self.smooth = loads if self.smooth is None else self.smooth + SMOOTH * (loads - self.smooth)
        if np.abs(self.smooth[:, :3]).max() < LEAST_LOAD:
            self.over = 0
            return
        if self.studs is None or self.studs_of != list(self.fixed):
            self.studs_of = list(self.fixed)
            centers = [self.weight_center(i) - [*PLATE_CORNER, TABLE + PLATE_HEIGHT] for i in self.fixed]
            self.studs = Studs(centers, self.studs_between(self.fixed), STUD)
        loads = self.smooth[self.studs_of]
        loads[:, 2] -= [self.volume(i) * REAL_WEIGHT for i in self.fixed]
        before = self.studs.move.copy()
        if self.studs.solve(loads) is not None:
            self.over = 0
            return
        self.over += 1
        parts = {self.studs_of[n] for n in self.studs.loose()} if self.over >= OVERLOADS else set()
        self.studs.move = before
        if parts:
            self.take_off(parts, np.linalg.norm(loads[:, :3], axis=1).max())

    def volume(self, i):
        return sum(np.prod(np.ptp(hull, axis=0)) for hull in self.types[self.goal[i]["type"]]["hulls"])

    def weight_center(self, i):
        turn, move = self.fixed[i]
        return [*PLATE_CORNER, TABLE + PLATE_HEIGHT] + (turn @ self.extent[self.goal[i]["type"]].mean(0) + move) * STUD

    def take_off(self, parts, newtons):
        """Make the parts of the build loose. Parts that are still on each other stay together."""
        taken = {i: self.fixed.pop(i) for i in parts}
        for i in taken:
            if i in self.sprung:
                self.free(i)
            self.place_fixed(i, None)
        self.smooth, self.over = None, 0
        while taken:
            wave, group = [next(iter(taken))], {}
            while wave:
                here = wave.pop()
                if here in taken:
                    group[here] = taken.pop(here)
                    wave += [b if a == here else a for a, b, _ in self.edges({**group, **taken}) if here in (a, b) and None not in (a, b)]
            self.make_group(group, np.eye(3), np.zeros(3))
        mujoco.mj_forward(self.model, self.data)
        self.events.append({"event": "off", "parts": sorted(parts), "newtons": round(float(newtons), 1)})

    def press_needed(self, fit):
        """The force that moves the group of this fit onto all studs below it (stud law), against the friction of each point."""
        if not self.law:
            return min(MOST_FORCE, STUD_FORCE * fit["studs"])
        group, anchored = self.groups[self.group_of(fit["part"])], fit["target"] is None or fit["target"] in self.fixed
        frame, corner = self.pose_of(fit["target"])
        shift = frame @ fit["turn"] @ group[fit["part"]][0].T
        poses = {i: (shift @ turn, corner + frame @ fit["move"] + shift @ (move - group[fit["part"]][1])) for i, (turn, move) in group.items()}
        others = self.fixed if anchored else {i: (self.body_pose(i)) for i in self.groups[self.group_of(fit["target"])]}
        rows, mine = self.studs_between({**poses, **others}, anchored), len(poses)
        return FRICTION * PRELOAD * sum(len(row[4]) for row in rows if (row[0] < mine) != (0 <= row[1] < mine))

    def press_in(self, part):
        group = self.groups[self.group_of(part)]
        bodies = {self.model.body(f"loose{i}").id for i in group}
        force, touched = self.push(bodies, lambda body: body not in bodies and body not in self.arm_bodies)
        if np.linalg.norm(force) < STUD_FORCE:
            return False
        targets = {self.owner[body][1] if body in self.owner else None for body in touched}
        fits = [fit for i, target in itertools.product(group, targets) if (fit := self.fit(i, target))]
        if self.real:
            fits = [fit for fit in fits if fit["aside"] < REAL_DISTANCE and fit["deep"] < REAL_DEPTH]
        else:
            fits = [fit for fit in fits if fit["aside"] < PRESS_DISTANCE and fit["deep"] < PRESS_DEPTH and fit["degrees"] < PRESS_DEGREES and force @ fit["axis"] > self.press_needed(fit)]
        if not fits:
            return False
        self.connect(min(fits, key=lambda fit: fit["far"]))
        return True

    def edges(self, poses):
        """The pairs (upper, lower, studs): sockets of the upper part are on studs of the lower part."""
        marks = {}
        for i, (turn, move) in poses.items():
            studs, sockets = self.points(self.goal[i]["type"])
            marks[i] = studs[:, :3] @ turn.T + move, studs[:, 3:] @ turn.T, sockets @ turn.T + move, turn[:, 2]
        marks[None] = GROUND[:, :3], GROUND[:, 3:], np.zeros((0, 3)), np.zeros(3)
        pairs = []
        for upper, lower in itertools.permutations(marks, 2):
            spots, axes = marks[lower][0][marks[lower][1] @ marks[upper][3] > 0.9], marks[upper][2]
            count = int((np.linalg.norm(spots[:, None] - axes, axis=2) < 0.05).sum()) if len(spots) and len(axes) else 0
            if count:
                pairs.append((upper, lower, count))
        return pairs

    def pull_off(self, name, part, side, fingers):
        root = None if name == "fixed" else self.group_of(part)
        poses = self.fixed if name == "fixed" else self.groups[root]
        if len(poses) < 2 and name == "loose" or name == "fixed" and part not in self.fixed:
            return False
        body = self.model.body(f"{name}{part}").id
        force, _ = self.push({body}, lambda other: other in fingers)
        axis = self.data.xmat[body].reshape(3, 3)[:, 2]
        pull = force @ axis
        if abs(pull) < STUD_FORCE or self.way[side][:3] @ axis * np.sign(pull) < LEAST_WAY:  # only an arm that must move away removes a part, not one that moves back from a press
            return False
        pairs = self.edges(poses)
        cut = [pair for pair in pairs if pair[0 if pull > 0 else 1] == part]
        if not cut or abs(pull) < np.clip(STUD_FORCE * sum(pair[2] for pair in cut), LEAST_PULL, MOST_FORCE):
            return False
        loose, wave = {part}, [part]
        while wave:
            here = wave.pop()
            for upper, lower, _ in (pair for pair in pairs if pair not in cut):
                for a, b in ((upper, lower), (lower, upper)):
                    if a == here and b not in loose:
                        loose.add(b)
                        wave.append(b)
        if name == "fixed":
            if None in loose:
                return False
            taken = {i: self.fixed.pop(i) for i in loose}
            for i in loose:
                self.place_fixed(i, None)
            self.make_group(dict(sorted(taken.items(), key=lambda item: item[0] != part)), np.eye(3), np.zeros(3))
        else:
            hands = {self.owner[self.model.geom_bodyid[geom]][1] for contact in self.data.contact for geom, pad in (contact.geom, contact.geom[::-1])
                     for other in self.robot.closed - {side} if pad in self.robot.pads[other] and self.model.geom_bodyid[geom] in self.owner}
            if not (hands & set(poses)) - loose:
                return False
            group, (frame, corner) = self.groups.pop(root), self.body_pose(root)
            for members in (loose, set(group) - loose):
                self.make_group({i: group[i] for i in members}, frame, corner)
        mujoco.mj_forward(self.model, self.data)
        self.events.append({"event": "off", "parts": sorted(loose), "newtons": round(abs(pull), 1)})
        return True

    def key_of(self, i, pose):
        return self.key(self.goal[i]["type"], self.goal[i]["color"], *pose)

    def possible(self, group):
        """True if the group is a piece of the goal, for some position and direction."""
        first = next(iter(group))
        kind, color = self.goal[first]["type"], self.goal[first]["color"]
        middle = self.extent[kind].mean(0)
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
        self.way = deltas
        problem = self.robot.move(deltas)
        self.way = {side: np.zeros(6) for side in SIDES}
        if not problem and any(changes.values()):
            released = [] if self.press else self.touched([side for side in self.robot.closed if changes[side] > 0])
            self.join(released)
            self.robot.grip(changes)
            self.join(released)
            if self.bag < len(self.bags) and self.correct() == sum(self.bags[:self.bag]) < len(self.goal):
                self.open_bag()
        return problem

    @property
    def attached(self):
        return [{"type": self.goal[i]["type"], "color": self.goal[i]["color"], "position": (move - self.base).tolist(), "rotation": turn.astype(int).tolist()} for i, (turn, move) in self.fixed.items()]

    def correct(self):
        return sum(self.key_of(i, pose) in self.keys for i, pose in self.fixed.items())

    def result(self):
        return "wrong position" if self.wrong and not self.press else "success" if self.correct() == len(self.goal) else None
