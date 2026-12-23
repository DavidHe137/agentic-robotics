"""Generalization exam scenes: robosuite Lift with a green cube and three new objects added. Unused objects are parked far behind the front camera."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lift"))
import env as lift_env
import numpy as np
import robosuite.utils.transform_utils as T
from robosuite.environments.manipulation.lift import Lift as RSLift
from robosuite.models.objects import BoxObject, BreadObject, CanObject, MilkObject
from robosuite.utils.mjcf_utils import CustomMaterial

NAMES = {"red": "red cube", "green": "green cube", "can": "red can", "bread": "bread", "milk": "milk carton"}
CONDS = ("base", "area", "object", "green", "named")
AREA = (0.16, 0.21)


def scene(cond, seed):
    """-> (target, {object: (x, y, yaw)}); base keeps robosuite's own placement, so it matches the original Lift eval."""
    rng = np.random.default_rng([seed, CONDS.index(cond)])
    inside = lambda: (*rng.uniform(-lift_env.RANGE, lift_env.RANGE, 2), rng.uniform(0, 2 * np.pi))
    if cond == "base":
        return "red", {}
    if cond == "area":
        while True:
            x, y = rng.uniform(-AREA[1], AREA[1], 2)
            if max(abs(x), abs(y)) >= AREA[0]:
                return "red", {"red": (x, y, rng.uniform(0, 2 * np.pi))}
    if cond == "object":
        t = ("can", "bread", "milk")[seed % 3]
        return t, {t: inside()}
    if cond == "green":
        return "green", {"green": inside()}
    rng = np.random.default_rng([seed // 2, 4])
    while True:
        a, b = inside(), inside()
        if np.hypot(a[0] - b[0], a[1] - b[1]) > 0.10:
            return ("red", "green")[seed % 2], {"red": a, "green": b}


class ExamLift(RSLift):
    def _load_model(self):
        super()._load_model()
        mat = lambda c: CustomMaterial(texture=f"Wood{c}", tex_name=f"{c.lower()}wood", mat_name=f"{c.lower()}wood_mat", tex_attrib={"type": "cube"},
                                       mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"})
        box = lambda n, c, rgba: BoxObject(name=n, size=[0.021] * 3, rgba=rgba, material=mat(c))
        self.cube = box("cube", "Red", [1, 0, 0, 1])
        self.objs = {"red": self.cube, "green": box("green", "Green", [0, 1, 0, 1]), "can": CanObject("can"), "bread": BreadObject("bread"), "milk": MilkObject("milk")}
        self.placement_initializer.reset()
        self.placement_initializer.add_objects(self.cube)
        from robosuite.models.tasks import ManipulationTask
        self.model = ManipulationTask(mujoco_arena=self.model.mujoco_arena, mujoco_robots=[r.robot_model for r in self.robots], mujoco_objects=list(self.objs.values()))


class Exam(lift_env.Lift):
    def __init__(self):
        from robosuite.utils.placement_samplers import UniformRandomSampler
        self.env = ExamLift(robots="Panda", has_renderer=False, has_offscreen_renderer=True, use_camera_obs=False, use_object_obs=True, control_freq=20,
                            horizon=100000, ignore_done=True, hard_reset=False, placement_initializer=UniformRandomSampler("ObjectSampler", x_range=[-0.1, 0.1], y_range=[-0.1, 0.1], ensure_object_boundary_in_range=False, reference_pos=(0, 0, 0.8), z_offset=0.01, rng=np.random.default_rng(0)))

    def reset(self, cond, seed):
        e = self.env
        self.target, place = scene(cond, seed)
        self.rest = None
        orig = e._reset_internal

        def placed():
            orig()
            tz = e.table_offset[2]
            for i, (n, ob) in enumerate(e.objs.items()):
                if n in place:
                    x, y, yaw = place[n]
                    pos = [e.table_offset[0] + x, e.table_offset[1] + y, tz + 0.01 - ob.bottom_offset[2]]
                elif n == "red" and cond == "base":
                    continue
                else:
                    pos, yaw = [30.0, 2.0 * i, 0.2], 0.0
                e.sim.data.set_joint_qpos(ob.joints[0], np.array([*pos, np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]))
        e._reset_internal = placed
        try:
            o = super().reset(seed)
        finally:
            e._reset_internal = orig
        self.present = list(place) or ["red"]
        self.rest = {n: self.pos(n)[2] for n in self.present}
        o["success"] = self.lifted(self.target)
        return o

    def pos(self, n):
        return self.env.sim.data.body_xpos[self.env.sim.model.body_name2id(self.env.objs[n].root_body)].copy()

    def facts(self, approach=0):
        """The camera, height and compute sentences of probe/rollout.py (exp/probe), word for word."""
        sim, tz = self.env.sim, self.table_z()
        cam = sim.model.camera_name2id("agentview")
        p = (sim.data.cam_xpos[cam] - np.array([0, 0, tz])) * 100
        look = -sim.data.cam_xmat[cam].reshape(3, 3)[:, 2] + 0.0
        order = [self.target] + [n for n in self.present if n != self.target]
        return (f"The front camera is at x={p[0]:.1f} y={p[1]:.1f} z={p[2]:.1f} cm, looks along the direction ({look[0]:.2f}, {look[1]:.2f}, {look[2]:.2f}) and has a {sim.model.cam_fovy[cam]:.0f} degree field of view.\n"
                + " ".join(f"The center of the {NAMES[n]} is at z={round(float(self.rest[n] - tz) * 100, 1)} cm while it rests there." for n in order)
                + f" To grasp the {NAMES[self.target]}, the tool point must be at the height of its center when the gripper closes.\n"
                + "Before each move, compute the x and y of the place you are moving to from where it appears in the front image and the camera pose above."
                + ("\nMove above the object first, then straight down to grasp it." if approach else ""))

    def lifted(self, n):
        tz = self.env.table_offset[2]
        return bool(self.pos(n)[2] > (tz + 0.04 if n in ("red", "green") else self.rest[n] + 0.02))

    def observe(self):
        return {"state": self.state(), "images": self.images(), "success": getattr(self, "rest", None) is not None and self.lifted(self.target)}

    def nearest(self):
        """The object within 5 cm of the gripper in x and y, else 'neither'."""
        p = self.obs["robot0_eef_pos"][:2]
        d = {n: float(np.linalg.norm(self.pos(n)[:2] - p)) for n in self.present}
        n = min(d, key=d.get)
        return n if d[n] < 0.05 else "neither"

    def expert(self):
        e, p, c = self.env, self.obs["robot0_eef_pos"], self.pos(self.target)
        hh = 0.0 if self.target != "milk" else e.objs["milk"].get_bounding_box_half_size()[2]
        above, gz = max(0.08, hh + 0.05), max(0.0, hh - 0.04)
        d = lambda t, g: {**{k: round(float(v) * 100, 1) for k, v in zip(("dx", "dy", "dz"), t - p)}, "gripper": g}
        if self.grip > 0:
            ok = e._check_grasp(gripper=e.robots[0].gripper, object_geoms=e.objs[self.target])
            return d(p + np.array([0, 0, 0.15 if ok else 0.06]), "close" if ok else "open")
        if np.linalg.norm((c - p)[:2]) > 0.01 or p[2] - c[2] > above + 0.02:
            return d(c + np.array([0, 0, above]), "open")
        return d(c + np.array([0, 0, gz]), "close")


if __name__ == "__main__":  # python scenes.py <cond> <first seed> <last seed>: expert check
    cond, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    env = Exam()
    for s in range(a, b):
        o = env.reset(cond, s)
        if s < a + int(os.environ.get("SHOW", 0)):
            for im, v in zip(o["images"], ("front", "wrist")):
                im.save(f"/tmp/{cond}{s}_{v}.png")
        n, closed = 0, None
        while not o["success"] and n < 8:
            act = env.expert()
            o = env.step(act)
            n += 1
            if act["gripper"] == "close" and closed is None:
                closed = env.nearest()
        print(json.dumps({"cond": cond, "seed": s, "target": env.target, "success": o["success"], "actions": n, "closed_on": closed}), flush=True)
