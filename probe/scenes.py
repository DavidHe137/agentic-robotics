import os

import numpy as np
from PIL import Image
from robosuite.utils import camera_utils as CU

import env as E

FRONT, WRIST = "agentview", "robot0_eye_in_hand"


class Scene:
    def __init__(self, task="Lift"):
        self.task = E.TASK = task
        self.lift = E.Lift()
        self.lift.images = lambda: None

    def reset(self, seed):
        E.TASK = self.task
        self.lift.reset(seed)

    @property
    def tool(self):
        return self.lift.obs["robot0_eef_pos"].copy()

    def pos(self, name="cube"):
        return self.lift.obs[name + "_pos"].copy()

    def go(self, target, gripper):
        for _ in range(2):
            self.act((target - self.tool) * 100, gripper)

    def act(self, d, gripper):
        self.lift.step({"dx": d[0], "dy": d[1], "dz": d[2], "gripper": gripper})

    def cm(self, p):
        return [round(float(v) * 100, 1) for v in p - np.array([0, 0, self.lift.table_z()])]

    def image(self, cam=FRONT, size=1024):
        im = self.lift.env.sim.render(camera_name=cam, width=size, height=size)[::-1]
        return Image.fromarray(np.ascontiguousarray(im))

    def pixel(self, p, cam=FRONT):
        m = CU.get_camera_transform_matrix(self.lift.env.sim, cam, 1000, 1000)
        q = m @ np.array([*p, 1.0])
        return [round(float(q[0] / q[2]), 1), round(float(q[1] / q[2]), 1)]

    def mask(self, name="cube", cam=FRONT, size=256):
        sim = self.lift.env.sim
        seg = sim.render(camera_name=cam, width=size, height=size, segmentation=True)[::-1]
        ids = [i for i in range(sim.model.ngeom) if (sim.model.geom_id2name(i) or "").startswith(name + "_")]
        return np.isin(seg[..., 1], ids)

    def box(self, m):
        ys, xs = np.nonzero(m)
        s = 1000 / m.shape[0]
        return [round(float(v), 1) for v in (xs.min() * s, ys.min() * s, (xs.max() + 1) * s, (ys.max() + 1) * s)] if len(xs) else None

    def state(self, grip=True):
        s = self.lift.state()
        t = f"Tool point: x={s['x']} y={s['y']} z={s['z']} cm."
        return t + (f" Gripper {s['gripper']}, width {s['width']} cm." if grip else "")
