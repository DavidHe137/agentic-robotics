import json
import os

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("PYOPENGL_PLATFORM", os.environ["MUJOCO_GL"])
import numpy as np
import robosuite as suite
from PIL import Image
from robosuite.utils.placement_samplers import UniformRandomSampler

TASK = os.environ.get("LIFT_TASK", "Lift")
RANGE = 0.15
IMG = int(os.environ.get("LIFT_IMG", 256))
MAX_STEPS_PER_MOVE = 80
INSTRUCTIONS = {
    "Lift": "pick up the red cube and lift it",
    "Stack": "pick up the red cube and stack it on top of the green cube",
    "PickPlaceCan": "pick up the red can and place it in the front-right compartment of the right bin (the one nearest the front camera, with a gray can picture in it)",
}


class Lift:
    def __init__(self):
        self.env = suite.make(TASK, robots="Panda", has_renderer=False, has_offscreen_renderer=True,
                              use_camera_obs=False, use_object_obs=True, control_freq=20, horizon=100000,
                              ignore_done=True, hard_reset=False)

    def reset(self, seed):
        e = self.env
        if TASK == "Lift":
            e.placement_initializer = UniformRandomSampler(
                name="ObjectSampler", mujoco_objects=e.cube, x_range=[-RANGE, RANGE], y_range=[-RANGE, RANGE],
                rotation=None, ensure_object_boundary_in_range=False, ensure_valid_placement=True,
                reference_pos=e.table_offset, z_offset=0.01, rng=np.random.default_rng(seed))
        else:
            for s in getattr(e.placement_initializer, "samplers", {"x": e.placement_initializer}).values():
                s.rng = np.random.default_rng(seed)
            e.placement_initializer.rng = np.random.default_rng(seed)
        e.rng = np.random.default_rng(seed)
        self.obs = e.reset()
        self.grip = -1.0
        for _ in range(10):
            self.obs, *_ = e.step(self._act(self.obs["robot0_eef_pos"]))
        return self.observe()

    def _act(self, target):
        a = np.zeros(7)
        a[:3] = np.clip((target - self.obs["robot0_eef_pos"]) / 0.05, -1, 1)
        a[6] = self.grip
        return a

    def table_z(self):
        e = self.env
        return e.table_offset[2] if hasattr(e, "table_offset") else e.bin1_pos[2]

    def state(self):
        p = (self.obs["robot0_eef_pos"] - np.array([0, 0, self.table_z()])) * 100
        w = float(self.obs["robot0_gripper_qpos"][0] - self.obs["robot0_gripper_qpos"][1]) * 100
        return {"x": round(float(p[0]), 1), "y": round(float(p[1]), 1), "z": round(float(p[2]), 1),
                "gripper": "closed" if self.grip > 0 else "open", "width": round(w, 1)}

    def images(self):
        out = []
        for cam in ("agentview", "robot0_eye_in_hand"):
            im = self.env.sim.render(camera_name=cam, width=IMG, height=IMG)[::-1]
            out.append(Image.fromarray(np.ascontiguousarray(im)))
        return out

    def observe(self):
        return {"state": self.state(), "images": self.images(), "success": bool(self.env._check_success())}

    def step(self, a):
        tz = self.table_z()
        cur = self.obs["robot0_eef_pos"]
        target = cur + np.array([a.get("dx", 0.0), a.get("dy", 0.0), a.get("dz", 0.0)], dtype=float) / 100
        target = np.clip(target, [-0.35, -0.6, tz + 0.0], [0.35, 0.6, tz + 0.45])
        for k in range(MAX_STEPS_PER_MOVE):
            if np.linalg.norm(target - self.obs["robot0_eef_pos"]) < 0.004 and k > 3:
                break
            self.obs, *_ = self.env.step(self._act(target))
        g = {"open": -1.0, "close": 1.0}.get(a.get("gripper"), self.grip)
        if g != self.grip:
            self.grip = g
            for _ in range(15):
                self.obs, *_ = self.env.step(self._act(self.obs["robot0_eef_pos"]))
        return self.observe()

    def held(self):
        e = self.env
        obj = {"Lift": lambda: e.cube, "Stack": lambda: e.cubeA, "PickPlaceCan": lambda: e.objects[e.object_id]}[TASK]()
        return e._check_grasp(gripper=e.robots[0].gripper, object_geoms=obj)

    def expert(self):
        o, e = self.obs, self.env
        p = o["robot0_eef_pos"]
        d = lambda t, g: {**{k: round(float(v) * 100, 1) for k, v in zip(("dx", "dy", "dz"), t - p)}, "gripper": g}
        c = {"Lift": "cube_pos", "Stack": "cubeA_pos", "PickPlaceCan": "Can_pos"}[TASK]
        c = o[c]
        if self.grip > 0 and not self.held():
            return d(p + np.array([0, 0, 0.06]), "open")
        if TASK == "Stack":
            goal, drop = o["cubeB_pos"], 0.025 + 0.02 + 0.006
        elif TASK == "PickPlaceCan":
            goal, drop = np.array(e.target_bin_placements[e.object_id]), 0.09
        if self.grip < 0 and TASK != "Lift" and np.linalg.norm((goal - c)[:2]) < 0.03 and c[2] < goal[2] + drop:
            return d(p + np.array([0, 0, 0.10]), "open")
        if self.grip < 0:
            if np.linalg.norm((c - p)[:2]) > 0.01 or p[2] - c[2] > 0.10:
                return d(c + np.array([0, 0, 0.08]), "open")
            return d(c, "close")
        if TASK == "Lift":
            return d(p + np.array([0, 0, 0.15]), "close")
        if np.linalg.norm((goal - c)[:2]) > 0.01:
            hover = max(p[2], goal[2] + drop + 0.06)
            if p[2] < goal[2] + drop + 0.04:
                return d(np.array([p[0], p[1], hover]), "close")
            return d(np.array([p[0] + goal[0] - c[0], p[1] + goal[1] - c[1], hover]), "close")
        return d(np.array([p[0], p[1], p[2] + goal[2] + drop - c[2]]), "open")


if __name__ == "__main__":
    import sys
    env = Lift()
    seeds = range(int(sys.argv[1]), int(sys.argv[2]))
    for s in seeds:
        o = env.reset(s)
        if s == seeds[0]:
            o["images"][0].save(f"/tmp/{TASK}_agent0.png"); o["images"][1].save(f"/tmp/{TASK}_wrist0.png")
        acts = []
        for t in range(10):
            a = env.expert()
            o = env.step(a)
            acts.append(a)
            if o["success"]:
                break
        print(json.dumps({"seed": s, "success": o["success"], "n": len(acts), "acts": acts, "final": o["state"]}), flush=True)
