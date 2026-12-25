import json
import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("PYOPENGL_PLATFORM", os.environ["MUJOCO_GL"])
import numpy as np
import robosuite.utils.transform_utils as T
from PIL import Image
from robosuite.environments.manipulation.lift import Lift
from robosuite.models.objects import BoxObject
from robosuite.models.tasks import ManipulationTask
from robosuite.utils.mjcf_utils import new_element
from robosuite.utils.placement_samplers import UniformRandomSampler

IMG = int(os.environ.get("LEGO_IMG", 1024))
SNAP = float(os.environ.get("LEGO_SNAP", 0.5)) / 100
SNAP_DEG = 10
P, H = 0.016, 0.0192
PLATE, PLATE_N, PLATE_H = np.array([0.0, -0.18]), 12, 0.006
REF = np.array([0.19, 0.13])
COLORS = {"red": (0.8, 0.05, 0.05, 1), "blue": (0.05, 0.2, 0.8, 1), "green": (0.05, 0.5, 0.15, 1), "yellow": (0.95, 0.75, 0.05, 1)}
N_LOOSE = 5
MAX_STEPS = 150
wrap = lambda d, per: (d + per / 2) % per - per / 2


def cells(b):
    w, h = (2, 4) if b["along"] == "y" else (4, 2)
    return {(b["x"] + i, b["y"] + j) for i in range(w) for j in range(h)}


def center(b):
    w, h = (2, 4) if b["along"] == "y" else (4, 2)
    return np.array([b["x"] + w / 2, b["y"] + h / 2]) * P


def canon(build):
    out = []
    for r in range(4):
        rot = []
        for b in build:
            w, h = (2, 4) if b["along"] == "y" else (4, 2)
            x, y, a = b["x"], b["y"], b["along"]
            for _ in range(r):
                x, y, w, h, a = -y - h, x, h, w, "x" if a == "y" else "y"
            rot.append((b["color"], x, y, a))
        x0, y0 = rot[0][1:3]
        out.append(tuple((c, x - x0, y - y0, a) for c, x, y, a in rot))
    return min(out)


def sample_build(rng):
    names = list(COLORS)
    build = [{"color": str(rng.choice(names)), "x": 0, "y": 0, "along": "x"}]
    for _ in range(2):
        opts = [b for a in "xy" for i in range(-4, 5) for j in range(-4, 5)
                for b in [{"color": "", "x": build[-1]["x"] + i, "y": build[-1]["y"] + j, "along": a}] if cells(b) & cells(build[-1])]
        build.append({**opts[rng.integers(len(opts))], "color": str(rng.choice(names))})
    return build


class LegoEnv(Lift):
    def _load_model(self):
        super()._load_model()
        self.bricks = [self._brick(f"brick{i}", True) for i in range(N_LOOSE)]
        self.refs = [self._brick(f"ref{i}", False) for i in range(3)]
        self.model = ManipulationTask(mujoco_arena=self.model.mujoco_arena, mujoco_robots=[r.robot_model for r in self.robots],
                                      mujoco_objects=[self.cube] + self.bricks + self.refs)
        self.placement_initializer.reset()
        self.placement_initializer.add_objects(self.cube)
        w, z, s = self.model.worldbody, self.table_offset[2], PLATE_N * P / 2
        w.append(new_element("geom", "plate", type="box", size=[s, s, PLATE_H / 2], pos=[*PLATE, z + PLATE_H / 2], rgba=[0.55, 0.55, 0.55, 1], group="1"))
        for i in range(PLATE_N):
            for j in range(PLATE_N):
                w.append(new_element("geom", f"plate_stud{i}_{j}", type="cylinder", size=[0.0048, 0.001], rgba=[0.62, 0.62, 0.62, 1], contype="0", conaffinity="0", group="1",
                                     pos=[PLATE[0] - s + (i + 0.5) * P, PLATE[1] - s + (j + 0.5) * P, z + PLATE_H + 0.001]))
        for b in self.bricks:
            self.model.equality.append(new_element("weld", b.name + "_weld", body1=b.root_body, active="false", solref=[0.005, 1]))

    def _brick(self, name, free):
        b = BoxObject(name=name, size=[2 * P - 0.0002, P - 0.0002, H / 2], rgba=[1, 1, 1, 1], density=400, friction=[1.5, 0.01, 0.001], joints="default" if free else None)
        for i in range(8):
            b._obj.append(new_element("geom", f"{name}_stud{i}", type="cylinder", size=[0.0048, 0.002], rgba=[1, 1, 1, 1], contype="0", conaffinity="0", group="1", mass="0",
                                      pos=[(i % 4 - 1.5) * P, (i // 4 - 0.5) * P, H / 2 + 0.002]))
        return b


class Lego:
    def __init__(self):
        self.env = LegoEnv(robots="Panda", has_renderer=False, has_offscreen_renderer=True, use_camera_obs=False, use_object_obs=True, control_freq=20,
                           horizon=10**6, ignore_done=True, hard_reset=False,
                           placement_initializer=UniformRandomSampler("ObjectSampler", x_range=[0, 0], y_range=[0, 0], ensure_object_boundary_in_range=False,
                                                                      reference_pos=(0, 0, 0.8), rng=np.random.default_rng(0)))

    def reset(self, seed):
        rng = np.random.default_rng(seed)
        self.build = sample_build(rng)
        need = [b["color"] for b in self.build]
        self.colors = [str(c) for c in rng.permutation(need + [str(c) for c in rng.choice(list(COLORS), N_LOOSE - 3)])]
        self.pinned, spots = {}, []
        while len(spots) < N_LOOSE:
            s = rng.uniform([-0.13, -0.02], [0.08, 0.22])
            if all(np.linalg.norm(s - q) > 0.088 for q in spots):
                spots.append(s)
                tries = 0
            else:
                tries += 1
                if tries > 500:
                    spots = []
        yaws = rng.uniform(-90, 90, N_LOOSE)
        e = self.env
        orig = e._reset_internal

        def placed():
            orig()
            m, d, z = e.sim.model, e.sim.data, e.table_offset[2]
            d.set_joint_qpos(e.cube.joints[0], np.array([30, 0, 0.2, 1, 0, 0, 0]))
            for i, b in enumerate(e.bricks):
                a = np.radians(yaws[i]) / 2
                d.set_joint_qpos(b.joints[0], np.array([*spots[i], z + H / 2 + 0.001, np.cos(a), 0, 0, np.sin(a)]))
                d._data.eq_active[m._model.equality(b.name + "_weld").id] = 0
                self._paint(b, self.colors[i])
            self.show(self.build, REF - self.mid(self.build), 0)
        c = e.sim.model.camera_name2id("agentview")
        if not hasattr(self, "cam"):
            self.cam = e.sim.model.cam_fovy[c], e.sim.model.cam_quat[c].copy(), e.sim.model.cam_pos[c].copy()
        e.sim.model.cam_fovy[c], e.sim.model.cam_quat[c], e.sim.model.cam_pos[c] = self.cam
        e._reset_internal = placed
        e.rng = np.random.default_rng(seed)
        np.random.seed(seed)
        self.obs = e.reset()
        e._reset_internal = orig
        self.grip, self.quat = -1.0, self.obs["robot0_eef_quat"].copy()
        self.home, self.turn = self.quat, self.yaw()
        self.turn0 = self.turn
        for _ in range(10):
            self._tick(self.obs["robot0_eef_pos"])
        return self.observe()

    def show(self, build, corner, base):
        m, z = self.env.sim.model, self.env.table_offset[2]
        for k, r in enumerate(self.env.refs):
            i = m.body_name2id(r.root_body)
            if k >= len(build):
                m.body_pos[i] = [30, k, 0.2]
                continue
            b = build[k]
            a = np.pi / 4 * (b["along"] == "y")
            m.body_pos[i] = [*(corner + center(b) + np.array(b.get("slip", (0, 0))) * P), z + base + H * (k + 0.5) + b.get("lift", 0) * H]
            m.body_quat[i] = [np.cos(a), 0, 0, np.sin(a)]
            self._paint(r, b["color"])

    def _paint(self, obj, color):
        m = self.env.sim.model._model
        b = m.body(obj.root_body)
        for g in range(b.geomadr[0], b.geomadr[0] + b.geomnum[0]):
            if m.geom_group[g] == 1:
                m.geom_matid[g] = -1
                m.geom_rgba[g] = COLORS[color]

    def _tick(self, target):
        a = np.zeros(7)
        a[:3] = np.clip((target - self.obs["robot0_eef_pos"]) / 0.05, -1, 1) * (0.5 if self.grip > 0 else 1)
        a[3:6] = np.clip(T.quat2axisangle(T.quat_multiply(self.quat, T.quat_inverse(self.obs["robot0_eef_quat"]))) / 0.5, -1, 1)
        a[6] = self.grip
        self.obs, *_ = self.env.step(a)

    def yaw(self):
        c = T.quat2mat(self.obs["robot0_eef_quat"])[:, 1]
        return float(wrap(np.degrees(np.arctan2(c[1], c[0])) - 90, 180))

    def pose(self, i):
        e = self.env
        b = e.sim.model.body_name2id(e.bricks[i].root_body)
        R = e.sim.data.body_xmat[b].reshape(3, 3)
        return e.sim.data.body_xpos[b] - [0, 0, e.table_offset[2]], float(wrap(np.degrees(np.arctan2(R[1, 0], R[0, 0])), 180)), R[2, 2]

    def state(self):
        p = (self.obs["robot0_eef_pos"] - [0, 0, self.env.table_offset[2]]) * 100
        q = self.obs["robot0_gripper_qpos"]
        return {**{k: round(float(v), 1) for k, v in zip("xyz", p)}, "yaw": round(self.yaw(), 1), "gripper": "closed" if self.grip > 0 else "open",
                "width": round(float(q[0] - q[1]) * 100, 1)}

    def images(self):
        return [Image.fromarray(np.ascontiguousarray(self.env.sim.render(camera_name=c, width=IMG, height=IMG)[::-1])) for c in ("agentview", "robot0_eye_in_hand")]

    def look(self, at, eye=None, fov=20):
        sim, up = self.env.sim, [0, 0, self.env.table_offset[2]]
        c = sim.model.camera_name2id("agentview")
        sim.model.cam_fovy[c], sim.model.cam_quat[c], sim.model.cam_pos[c] = self.cam
        if eye is not None:
            sim.model.cam_pos[c] = np.array(eye) + up
        z = sim.model.cam_pos[c] - at - up
        z /= np.linalg.norm(z)
        x = np.cross([0, 0, 1], z) / np.linalg.norm(np.cross([0, 0, 1], z))
        sim.model.cam_fovy[c] = fov
        sim.model.cam_quat[c] = np.roll(T.mat2quat(np.stack([x, np.cross(z, x), z], 1)), 1)
        sim.forward()
        return self.images()[0]

    def closeup(self, at=(*REF, 1.5 * H), square=False):
        return self.look(at, None if not square else np.array(at) + ([0.45, 0, 0.45] if square == 1 else [0.02, 0, 0.636]))

    def pixel(self, p):
        sim = self.env.sim
        c = sim.model.camera_name2id("agentview")
        d = (p + [0, 0, self.env.table_offset[2]] - sim.data.cam_xpos[c]) @ sim.data.cam_xmat[c].reshape(3, 3)
        f = 500 / np.tan(np.radians(sim.model.cam_fovy[c]) / 2)
        return 500 - f * d[0] / d[2], 500 + f * d[1] / d[2]

    def placed(self):
        return [self.pinned[i] for i in sorted(self.pinned, key=lambda i: self.pinned[i]["layer"])]

    def score(self):
        got = self.placed()
        if [b["layer"] for b in got] != list(range(len(got))):
            return 0
        return max((n for n in range(1, min(len(got), 3) + 1) if canon(got[:n]) == canon(self.build[:n])), default=0)

    def observe(self):
        n = self.score()
        return {"state": self.state(), "images": self.images(), "correct": n, "attached": len(self.pinned), "success": n == 3 and len(self.pinned) == 3}

    def _snap(self):
        e, origin = self.env, PLATE - PLATE_N * P / 2
        for i in range(N_LOOSE):
            p, yaw, up = self.pose(i)
            if i in self.pinned or up < 0.99:
                continue
            layer = (p[2] - H / 2 - PLATE_H) / H
            along = "x" if abs(yaw) < 45 else "y"
            w, h = (4, 2) if along == "x" else (2, 4)
            g = (p[:2] - origin) / P - np.array([w, h]) / 2
            r = np.round(g).astype(int)
            b = {"color": self.colors[i], "x": int(r[0]), "y": int(r[1]), "along": along, "layer": round(layer)}
            under = cells(b) <= {(x, y) for x in range(PLATE_N) for y in range(PLATE_N)} if b["layer"] == 0 else \
                any(q["layer"] == b["layer"] - 1 and cells(q) & cells(b) for q in self.pinned.values())
            if abs(layer - b["layer"]) * H > 0.004 or b["layer"] < 0 or not under or np.abs(g - r).max() * P > SNAP or abs(wrap(yaw, 90)) > SNAP_DEG:
                continue
            m, d = e.sim.model._model, e.sim.data._data
            eq, a = m.equality(e.bricks[i].name + "_weld").id, np.pi / 4 * (along == "y")
            pos = np.array([*(origin + center(b)), e.table_offset[2] + PLATE_H + H * (b["layer"] + 0.5)])
            quat = np.array([np.cos(a), 0, 0, np.sin(a)])
            m.eq_data[eq] = [0, 0, 0, *(-pos @ T.quat2mat(np.array([0.0, 0.0, quat[3], quat[0]]))), quat[0], 0, 0, -quat[3], 1]
            d.eq_active[eq] = 1
            e.sim.data.set_joint_qpos(e.bricks[i].joints[0], np.concatenate([pos, quat]))
            e.sim.data.set_joint_qvel(e.bricks[i].joints[0], np.zeros(6))
            e.sim.forward()
            self.pinned[i] = b

    def step(self, a):
        z = self.env.table_offset[2]
        target = np.clip(self.obs["robot0_eef_pos"] + np.array([a["dx"], a["dy"], a["dz"]]) / 100, [-0.35, -0.4, z + 0.005], [0.35, 0.4, z + 0.45])
        way, turn = self.obs["robot0_eef_pos"].copy(), self.turn + a["dyaw"]
        turn = turn if abs(turn) <= 100 else wrap(turn, 180)
        rot = 0
        for k in range(MAX_STEPS):
            way += (target - way) * min(1, 0.02 / max(np.linalg.norm(target - way), 1e-9))
            self.turn += np.clip(turn - self.turn, -5, 5) if rot < 0.4 else 0
            self.quat = T.quat_multiply(T.axisangle2quat(np.array([0, 0, np.radians(self.turn - self.turn0)])), self.home)
            rot = np.linalg.norm(T.quat2axisangle(T.quat_multiply(self.quat, T.quat_inverse(self.obs["robot0_eef_quat"]))))
            if np.linalg.norm(target - self.obs["robot0_eef_pos"]) < 0.0015 and self.turn == turn and rot < 0.02 and k > 3:
                break
            self._tick(way)
        g = {"open": -1.0, "close": 1.0}.get(a["gripper"], self.grip)
        if g != self.grip:
            if g < 0:
                self._snap()
            self.grip = g
            for _ in range(15):
                self._tick(target)
        if self.grip < 0:
            self._snap()
        return self.observe()

    def mid(self, build):
        c = np.array([x for b in build for x in cells(b)])
        return (c.min(0) + c.max(0) + 1) / 2 * P

    def goal(self, k):
        off = np.round(PLATE_N / 2 - self.mid(self.build) / P) * P + PLATE - PLATE_N * P / 2
        return np.array([*(center(self.build[k]) + off), PLATE_H + H * (k + 0.5)]), 0.0 if self.build[k]["along"] == "x" else 90.0

    def expert(self):
        p = self.obs["robot0_eef_pos"] - [0, 0, self.env.table_offset[2]]
        k, y = len(self.pinned), self.yaw()
        act = lambda t, g, dyaw=0.0: {**{n: round(float(v) * 100, 1) for n, v in zip(("dx", "dy", "dz"), t - p)}, "dyaw": round(float(dyaw), 1), "gripper": g}
        goal, gyaw = self.goal(min(k, 2))
        if self.grip > 0:
            q = self.obs["robot0_gripper_qpos"]
            if q[0] - q[1] < 0.025:
                return act(p + [0, 0, 0.08], "open")
            i = min(range(N_LOOSE), key=lambda j: np.linalg.norm(self.pose(j)[0] - p) + (j in self.pinned))
            c, by, _ = self.pose(i)
            if np.linalg.norm((goal - c)[:2]) > 0.003 or abs(wrap(gyaw - by, 180)) > 3:
                if c[2] < goal[2] + 0.04:
                    return act(p + [0, 0, goal[2] + 0.06 - c[2]], "close")
                return act(p + [*(goal - c)[:2], 0], "close", wrap(gyaw - by, 180))
            return act(p + [*(goal - c)[:2], goal[2] - c[2] + 0.001], "open")
        near = min([np.linalg.norm((self.pose(j)[0] - p)) for j in self.pinned], default=1)
        if near < 0.04:
            return act(p + [0, 0, 0.08], "open")
        i = min((j for j in range(N_LOOSE) if j not in self.pinned and self.colors[j] == self.build[k]["color"]), key=lambda j: np.linalg.norm(self.pose(j)[0] - p))
        c, by, _ = self.pose(i)
        if np.linalg.norm((c - p)[:2]) > 0.01 or abs(wrap(by - y, 180)) > 4:
            return act(np.array([c[0], c[1], 0.12]), "open", wrap(by - y, 180))
        return act(c + [0, 0, 0.003], "close")


if __name__ == "__main__":
    env = Lego()
    for s in range(int(sys.argv[1]), int(sys.argv[2])):
        o = env.reset(s)
        frames, n = [o["images"][0]], 0
        while not o["success"] and n < 30:
            a = env.expert()
            o = env.step(a)
            n += 1
            frames.append(o["images"][0])
            if os.environ.get("V"):
                print(a, o["state"], o["correct"], o["attached"], [np.round(env.pose(i)[0] * 100, 1).tolist() for i in range(N_LOOSE)], env.colors, flush=True)
        if os.environ.get("SHOW"):
            for i in (0, len(frames) // 2, -1):
                frames[i].save(f"/tmp/lego{s}_{i}.png")
        print(json.dumps({"seed": s, "success": o["success"], "correct": o["correct"], "attached": o["attached"], "actions": n, "build": env.build}), flush=True)
