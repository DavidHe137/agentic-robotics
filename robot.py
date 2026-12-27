import subprocess
from pathlib import Path

import mujoco
import numpy as np

MENAGERIE, COMMIT = "https://github.com/google-deepmind/mujoco_menagerie", "0b8773ab17a2472e819ac366cd9f73d4df352435"
ASSETS = Path(__file__).with_name(".menagerie")
SIDES = {"left": 1, "right": -1}
SPACING = 0.61
TOOL = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, -1]])
OPEN, SHUT = 0.0475, -0.005
SPEED, JOINT_SPEED, START_TIME = 0.2, 1.0, 0.5
WAY, WAY_ANGLE = 0.01, 0.05
BLOCKED, LAG, FILM_STEPS = 0.15, 0.003, 100
MOST_TORQUE = 20  # newton meters from contact on one joint, where the robot stops, as a real arm does after a collision
DAMPING, CORRECTION = 15, 0.008
POSITION_ERROR, ANGLE_ERROR = 0.0005, 0.005


def download():
    if not (ASSETS / "i2rt_yam").exists():
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", MENAGERIE, ASSETS], check=True)
        subprocess.run(["git", "-C", ASSETS, "sparse-checkout", "set", "i2rt_yam"], check=True)
        subprocess.run(["git", "-C", ASSETS, "checkout", "-q", COMMIT], check=True)


def add_arms(spec):
    download()
    for side, sign in SIDES.items():
        arm = mujoco.MjSpec.from_file(str(ASSETS / "i2rt_yam" / "yam_linear_4310.xml"))
        for key in arm.keys:
            arm.delete(key)
        arm.body("wrist_camera").gravcomp = 1
        arm.equalities[0].solref, arm.equalities[0].solimp = [0.004, 1], [0.99, 0.999, 0.001, 0.5, 2]  # the two fingers move as one
        for i in (1, 2, 3):
            arm.actuator(f"joint{i}").biasprm[2] = -DAMPING
        spec.attach(arm, prefix=f"{side}_", frame=spec.worldbody.add_frame(pos=[0, sign * SPACING / 2, 0]))


def to_matrix(rpy):
    (a, b, c), (d, e, f) = np.cos(rpy), np.sin(rpy)
    return np.array([[c * b, c * e * d - f * a, c * e * a + f * d], [f * b, f * e * d + c * a, f * e * a - c * d], [-e, b * d, b * a]])


def to_rpy(rotation):
    return np.array([np.arctan2(rotation[2, 1], rotation[2, 2]), np.arcsin(np.clip(-rotation[2, 0], -1, 1)), np.arctan2(rotation[1, 0], rotation[0, 0])])


class Robot:
    def __init__(self, model, data):
        self.model, self.data, self.plan = model, data, mujoco.MjData(model)
        self.site = {side: model.site(f"{side}_grasp_site").id for side in SIDES}
        self.joints = {side: np.array([model.joint(f"{side}_joint{i}").qposadr[0] for i in range(1, 7)]) for side in SIDES}
        self.dofs = {side: np.array([model.joint(f"{side}_joint{i}").dofadr[0] for i in range(1, 7)]) for side in SIDES}
        self.motors = {side: np.array([model.actuator(f"{side}_joint{i}").id for i in range(1, 7)]) for side in SIDES}
        self.fingers = {side: [model.joint(f"{side}_{finger}_finger").qposadr[0] for finger in SIDES] for side in SIDES}
        self.grippers = {side: model.actuator(f"{side}_gripper").id for side in SIDES}
        self.pads = {side: {model.geom(f"{side}_{finger}_pad").id for finger in SIDES} for side in SIDES}
        self.offset = {side: np.zeros(6) for side in SIDES}
        self.closed, self.steps, self.film, self.watch = set(), 0, None, None
        for side in SIDES:
            data.qpos[self.fingers[side]] = data.ctrl[self.grippers[side]] = OPEN
        mujoco.mj_forward(model, data)

    def pose(self, side, data=None):
        data = data or self.data
        return data.site_xpos[self.site[side]].copy(), to_rpy(data.site_xmat[self.site[side]].reshape(3, 3) @ TOOL)

    def width(self, side):
        return self.data.qpos[self.fingers[side]].sum()

    def solve(self, side, position, rpy):
        plan, joints, dofs = self.plan, self.joints[side], self.dofs[side]
        low, high = self.model.jnt_range[self.model.dof_jntid[dofs]].T
        goal, move, spin = to_matrix(rpy) @ TOOL.T, np.zeros((3, self.model.nv)), np.zeros((3, self.model.nv))
        for _ in range(60):
            mujoco.mj_kinematics(self.model, plan)
            mujoco.mj_comPos(self.model, plan)
            now = plan.site_xmat[self.site[side]].reshape(3, 3)
            error = np.r_[position - plan.site_xpos[self.site[side]], sum(np.cross(now[:, i], goal[:, i]) for i in range(3)) / 2]
            if np.linalg.norm(error[:3]) < POSITION_ERROR and np.linalg.norm(error[3:]) < ANGLE_ERROR:
                return plan.qpos[joints].copy()
            mujoco.mj_jacSite(self.model, plan, move, spin, self.site[side])
            jacobian = np.vstack([move, spin])[:, dofs]
            step = jacobian.T @ np.linalg.solve(jacobian @ jacobian.T + 1e-5 * np.eye(6), error)
            plan.qpos[joints] = np.clip(plan.qpos[joints] + step, low, high)
        return None

    def move(self, deltas):
        start = {side: self.pose(side) for side in SIDES}
        ways = max(1, int(np.ceil(max(max(np.linalg.norm(delta[:3]) / WAY, np.abs(delta[3:]).max() / WAY_ANGLE) for delta in deltas.values()))))
        self.plan.qpos[:] = self.data.qpos
        path = [{side: self.data.qpos[self.joints[side]].copy() for side in SIDES}]
        for way in range(1, ways + 1):
            path.append({})
            for side, delta in deltas.items():
                solved = self.solve(side, start[side][0] + delta[:3] * way / ways, start[side][1] + delta[3:] * way / ways) if delta.any() else path[0][side]
                if solved is None:
                    return f"Nothing moved: the target of {side}_arm is out of reach. Along the requested change it can go at most {100 * (way - 1) // ways}%."
                path[-1][side] = solved
        joints = {side: np.array([point[side] for point in path]) for side in SIDES}
        times = [0] + [max(max(np.abs(np.diff(joints[side][way:way + 2], axis=0)).max() / JOINT_SPEED, np.linalg.norm(deltas[side][:3]) / ways / SPEED) for side in SIDES) for way in range(ways)]
        times, dt = np.cumsum(times), self.model.opt.timestep
        steps = int((times[-1] + START_TIME) / dt)
        before = path[0]
        for step in range(1, steps + 1):
            part = step / steps
            now = times[-1] * (3 * part ** 2 - 2 * part ** 3)  # start and stop softly
            goal = {side: np.array([np.interp(now, times, joint) for joint in joints[side].T]) for side in SIDES}
            self.step(goal, {side: (goal[side] - before[side]) / dt for side in SIDES})
            before = goal
            for side in SIDES:
                error, moved, torque = goal[side] - self.data.qpos[self.joints[side]], goal[side] - path[0][side], self.data.qfrc_constraint[self.dofs[side]]
                if np.abs(error).max() > BLOCKED or (-torque * np.sign(moved))[np.abs(moved) > LAG].max(initial=0) > MOST_TORQUE:
                    return self.stop()
        return self.settle(path[-1])

    def step(self, goal, speed):
        for side, motors in self.motors.items():
            stiffness, damping = self.model.actuator_gainprm[motors, 0], -self.model.actuator_biasprm[motors, 2]
            self.data.ctrl[motors] = goal[side] + speed[side] * damping / stiffness + self.offset[side]
        mujoco.mj_step(self.model, self.data)
        self.steps += 1
        if self.watch:
            self.watch()
        if self.film and self.steps % FILM_STEPS == 0:
            self.film()

    def settle(self, goal):
        for step in range(500):
            error = {side: goal[side] - self.data.qpos[self.joints[side]] for side in SIDES}
            worst = max(np.abs(e).max() for e in error.values())
            if step > 50 and worst < 0.0005 and max(np.abs(self.data.qvel[self.dofs[side]]).max() for side in SIDES) < 0.02:
                return None
            for side in SIDES:
                self.offset[side] = np.clip(self.offset[side] + CORRECTION * error[side], -0.05, 0.05)
            self.step(goal, dict.fromkeys(SIDES, 0))
        return self.stop() if worst > 0.01 else None

    def stop(self):
        self.offset = {side: np.zeros(6) for side in SIDES}
        self.hold(100)
        return "Something keeps the arms from their targets, so the robot stopped."

    def hold(self, steps):
        goal = {side: self.data.qpos[self.joints[side]].copy() for side in SIDES}
        for _ in range(steps):
            self.step(goal, dict.fromkeys(SIDES, 0))

    def grip(self, changes):
        start = {side: self.data.ctrl[self.grippers[side]] for side in SIDES}
        goal = {side: SHUT if change < 0 else np.clip((self.width(side) + change) / 2, 0, OPEN) if change > 0 else start[side] for side, change in changes.items()}
        self.closed = {side for side in SIDES if changes[side] < 0 or changes[side] == 0 and side in self.closed}
        joints = {side: self.data.qpos[self.joints[side]].copy() for side in SIDES}
        for step in range(1, 301):
            for side, motor in self.grippers.items():
                self.data.ctrl[motor] = start[side] + (goal[side] - start[side]) * min(1, step / 150)
            self.step(joints, dict.fromkeys(SIDES, 0))

    def held(self):
        pads = set().union(*(self.pads[side] for side in self.closed))
        pairs = [set(pair) for pair in self.data.contact.geom.tolist() if set(pair) & pads]
        return {self.model.geom_bodyid[geom] for pair in pairs for geom in pair - pads}
