import json
import os

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("PYOPENGL_PLATFORM", os.environ["MUJOCO_GL"])
import numpy as np
import robosuite as suite
from PIL import Image
import robosuite.utils.transform_utils as T
from robosuite.utils.placement_samplers import UniformRandomSampler

TASK = os.environ.get("LIFT_TASK", "Lift")
RANGE = 0.15
IMG = int(os.environ.get("LIFT_IMG", 256))
MAX_STEPS_PER_MOVE = 80
INSTRUCTIONS = {
    "Lift": "pick up the red cube and lift it",
    "Stack": "pick up the red cube and stack it on top of the green cube",
    "PickPlaceCan": "pick up the red can and place it in the front-right compartment of the right bin (the one nearest the front camera, with a gray can picture in it)",
    "NutAssemblySquare": "pick up the square nut by its handle and put it onto the square peg",
    "PickPlaceMilk": "pick up the milk carton and place it in the back-left compartment of the right bin (with a gray milk carton picture in it)",
    "PickPlaceBread": "pick up the bread and place it in the front-left compartment of the right bin (the one nearest the front camera on the left, with a gray bread picture in it)",
    "PickPlaceCereal": "pick up the cereal box and place it in the back-right compartment of the right bin (with a gray cereal box picture in it)",
}
PP = TASK.startswith("PickPlace")
YAW = TASK in ("NutAssemblySquare", "PickPlaceCereal")
GRASP_YAW = float(os.environ.get("GRASP_YAW", 90))
SLOW = TASK in ("PickPlaceMilk", "PickPlaceCereal")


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
        self.quat = self.obs["robot0_eef_quat"].copy()
        for _ in range(10):
            self.obs, *_ = e.step(self._act(self.obs["robot0_eef_pos"]))
        return self.observe()

    def _act(self, target):
        a = np.zeros(7)
        a[:3] = np.clip((target - self.obs["robot0_eef_pos"]) / 0.05, -1, 1) * (0.4 if self.grip > 0 and SLOW else 1.0)
        if YAW:
            err = T.quat_multiply(self.quat, T.quat_inverse(self.obs["robot0_eef_quat"]))
            a[3:6] = np.clip(T.quat2axisangle(err) / 0.5, -1, 1)
        a[6] = self.grip
        return a

    def yaw(self):
        return float(T.mat2euler(T.quat2mat(self.obs["robot0_eef_quat"]))[2])

    def table_z(self):
        e = self.env
        return e.table_offset[2] if hasattr(e, "table_offset") else e.bin1_pos[2]

    def state(self):
        p = (self.obs["robot0_eef_pos"] - np.array([0, 0, self.table_z()])) * 100
        w = float(self.obs["robot0_gripper_qpos"][0] - self.obs["robot0_gripper_qpos"][1]) * 100
        s = {"x": round(float(p[0]), 1), "y": round(float(p[1]), 1), "z": round(float(p[2]), 1),
             "gripper": "closed" if self.grip > 0 else "open", "width": round(w, 1)}
        if YAW:
            s["yaw"] = round(float(np.degrees(T.mat2euler(T.quat2mat(self.quat))[2])), 1)
        return s

    def images(self):
        out = []
        for cam in ("agentview", "robot0_eye_in_hand"):
            im = self.env.sim.render(camera_name=cam, width=IMG, height=IMG)[::-1]
            out.append(Image.fromarray(np.ascontiguousarray(im)))
        return out

    def objects(self):
        e, z = self.env, np.array([0, 0, self.table_z()])
        names = {"Lift": {"red cube": "cube"}, "Stack": {"red cube": "cubeA", "green cube": "cubeB"}}.get(TASK) or {INSTRUCTIONS[TASK].split(" and place")[0].split("up the ")[1]: TASK[len("PickPlace"):]}
        out = {k: self.obs[v + "_pos"] - z for k, v in names.items()}
        if PP:
            out["target compartment floor"] = np.array(e.target_bin_placements[e.object_id]) - z
        return {k: [round(float(v) * 100, 1) for v in p] for k, p in out.items()}

    def camera(self):
        sim = self.env.sim
        cam = sim.model.camera_name2id("agentview")
        p = (sim.data.cam_xpos[cam] - np.array([0, 0, self.table_z()])) * 100
        look = -sim.data.cam_xmat[cam].reshape(3, 3)[:, 2] + 0.0
        return f"The front camera is at x={p[0]:.1f} y={p[1]:.1f} z={p[2]:.1f} cm, looks along the direction ({look[0]:.2f}, {look[1]:.2f}, {look[2]:.2f}) and has a {sim.model.cam_fovy[cam]:.0f} degree field of view."

    def observe(self):
        return {"state": self.state(), "images": self.images(), "objects": self.objects(), "success": bool(self.env._check_success())}

    def step(self, a):
        tz = self.table_z()
        cur = self.obs["robot0_eef_pos"]
        target = cur + np.array([a.get("dx", 0.0), a.get("dy", 0.0), a.get("dz", 0.0)], dtype=float) / 100
        target = np.clip(target, [-0.35, -0.6, tz + 0.0], [0.35, 0.6, tz + 0.45])
        if YAW and a.get("dyaw"):
            self.quat = T.quat_multiply(T.axisangle2quat(np.array([0, 0, np.radians(float(a["dyaw"]))])), self.quat)
        for k in range(MAX_STEPS_PER_MOVE):
            rot = np.linalg.norm(T.quat2axisangle(T.quat_multiply(self.quat, T.quat_inverse(self.obs["robot0_eef_quat"])))) if YAW else 0
            if np.linalg.norm(target - self.obs["robot0_eef_pos"]) < 0.004 and rot < 0.03 and k > 3:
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
        obj = {"Lift": lambda: e.cube, "Stack": lambda: e.cubeA, "PickPlaceCan": lambda: e.objects[e.object_id], "PickPlaceMilk": lambda: e.objects[e.object_id],
               "PickPlaceBread": lambda: e.objects[e.object_id], "PickPlaceCereal": lambda: e.objects[e.object_id],
               "NutAssemblySquare": lambda: [g for g in e.nuts[e.nut_id].contact_geoms]}[TASK]()
        return e._check_grasp(gripper=e.robots[0].gripper, object_geoms=obj)

    def nut_expert(self):
        o, e = self.obs, self.env
        m, sd = e.sim.model, e.sim.data
        p = o["robot0_eef_pos"]
        c = o["SquareNut_pos"]
        h = sd.site_xpos[m.site_name2id("SquareNut_handle_site")]
        peg = sd.body_xpos[e.peg1_body_id]
        wrap = lambda x, per: (x + per / 2) % per - per / 2
        d = lambda t, g, dyaw=0.0: {**{k: round(float(v) * 100, 1) for k, v in zip(("dx", "dy", "dz"), t - p)}, "gripper": g,
                                    "dyaw": round(float(dyaw), 1)}
        gy = np.degrees(self.yaw())
        ny = np.degrees(T.mat2euler(T.quat2mat(o["SquareNut_quat"]))[2])
        if self.grip > 0 and not self.held():
            return d(p + np.array([0, 0, 0.06]), "open")
        if self.grip < 0:
            if e.on_peg(c, 0):
                return d(p + np.array([0, 0, 0.10]), "open")
            hd = np.degrees(np.arctan2(*(h - c)[1::-1]))
            dyaw = wrap(hd + 90 - gy, 180)
            if abs(dyaw) > 4 or np.linalg.norm((h - p)[:2]) > 0.008 or p[2] - h[2] > 0.10:
                return d(h + np.array([0, 0, 0.08]), "open", dyaw)
            return d(h, "close")
        hover = peg[2] + 0.17
        rot = min([wrap(t - ny, 360) for t in (90, 180, -90)], key=abs)
        err = (peg - c)[:2]
        if c[2] < hover - 0.03 and (abs(rot) > 3 or np.linalg.norm(err) > 0.008):
            return d(np.array([p[0], p[1], p[2] + hover - c[2]]), "close")
        if abs(rot) > 3:
            return d(p, "close", rot)
        if np.linalg.norm(err) > 0.008 or c[2] > peg[2] + 0.115:
            return d(p + np.array([err[0], err[1], -0.02 if np.linalg.norm(err) < 0.008 else 0.0]), "close")
        return d(p, "open")

    def expert(self):
        if TASK == "NutAssemblySquare":
            return self.nut_expert()
        o, e = self.obs, self.env
        p = o["robot0_eef_pos"]
        d = lambda t, g, dyaw=None: {**{k: round(float(v) * 100, 1) for k, v in zip(("dx", "dy", "dz"), t - p)}, "gripper": g,
                                     **({"dyaw": round(float(dyaw or 0.0), 1)} if YAW else {})}
        name = {"Lift": "cube", "Stack": "cubeA"}.get(TASK, TASK[len("PickPlace"):])
        c = o[name + "_pos"]
        hh = e.objects[e.object_id].get_bounding_box_half_size()[2] if TASK in ("PickPlaceMilk", "PickPlaceCereal") else 0.0
        above, gz = max(0.08, hh + 0.05), max(0.0, hh - 0.04)
        if self.grip > 0 and not self.held():
            return d(p + np.array([0, 0, 0.06]), "open")
        if TASK == "Stack":
            goal, drop = o["cubeB_pos"], 0.025 + 0.02 + 0.006
        elif PP:
            goal, drop = np.array(e.target_bin_placements[e.object_id]), max(0.09, hh + 0.03)
        if self.grip < 0 and TASK != "Lift" and np.linalg.norm((goal - c)[:2]) < 0.03 and c[2] < goal[2] + drop:
            return d(p + np.array([0, 0, 0.10]), "open")
        if self.grip < 0:
            dyaw = 0.0
            if YAW:
                oy = np.degrees(T.mat2euler(T.quat2mat(o[name + "_quat"]))[2])
                dyaw = (oy + GRASP_YAW - np.degrees(self.yaw()) + 90) % 180 - 90
            if abs(dyaw) > 4 or np.linalg.norm((c - p)[:2]) > 0.01 or p[2] - c[2] > above + 0.02:
                return d(c + np.array([0, 0, above]), "open", dyaw)
            return d(c + np.array([0, 0, gz]), "close")
        if TASK == "Lift":
            return d(p + np.array([0, 0, 0.15]), "close")
        if np.linalg.norm((goal - c)[:2]) > 0.01:
            hover = max(p[2], goal[2] + drop + (0.10 if SLOW else 0.06))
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
        for t in range(int(os.environ.get("MAXA", 10))):
            a = env.expert()
            o = env.step(a)
            acts.append(a)
            if o["success"]:
                break
        print(json.dumps({"seed": s, "success": o["success"], "n": len(acts), "acts": acts, "final": o["state"]}), flush=True)
