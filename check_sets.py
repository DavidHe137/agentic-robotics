"""A scripted builder for the sets. It reads the exact part positions, and shows that the arms can build a set: check_sets.py OUT wall,tower 2"""
import itertools
import json
import multiprocessing
import sys

import mujoco
import numpy as np

from build import STUD, PLATE_CORNER, PLATE_HEIGHT, TABLE
from episode import ARM, Episode
from robot import SIDES, SPACING

CORNER = np.array([*PLATE_CORNER, TABLE + PLATE_HEIGHT])
SYMMETRIC = ("Brick 2 x 2", "Brick 2 x 4", "Plate 2 x 4", "Plate 2 x 3", "Plate 2 x 8")
ABOVE, PRESS, REAL_PRESS, PARK, DROP = 0.07, 0.025, 0.045, 0.4, 0.0045


class Builder:
    def __init__(self, episode):
        self.episode, self.env, self.robot = episode, episode.env, episode.env.robot
        self.press = REAL_PRESS if getattr(self.env, "real", False) else PRESS

    def act(self, side, position=None, yaw=None, width=0, relative=None):
        deltas = {s: np.zeros(6) for s in SIDES}
        now, rpy = self.robot.pose(side)
        if position is not None:
            deltas[side][:3] = position - now
        if relative is not None:
            deltas[side][:3] = relative
        straight = np.pi / 2 + np.arctan2(now[1] - SIDES[side] * SPACING / 2, now[0])
        rpy[2] += 2 * np.pi * np.round((straight - rpy[2]) / (2 * np.pi))  # a wrist cannot turn a full circle
        if position is not None or relative is not None:
            deltas[side][3:] = [-rpy[0], -rpy[1], 0 if yaw is None else yaw - rpy[2]]
        action = {f"{s}_arm": dict(zip(ARM, [*(100 * deltas[s][:3]).round(2), *deltas[s][3:].round(3)])) for s in SIDES}
        action |= {f"{s}_gripper": {"width": 100 * width if s == side else 0} for s in SIDES}
        self.end = self.end or self.episode.act(f"```json\n{json.dumps(action)}\n```")
        return self.env.problem if hasattr(self.env, "problem") else self.episode.problem

    def yaws(self, side, target, angle):
        """The two gripper yaws for this pinch direction. The first one is easier for the arm."""
        straight = np.pi / 2 + np.arctan2(target[1] - SIDES[side] * SPACING / 2, target[0])
        first = straight + (angle - straight + np.pi / 2) % np.pi - np.pi / 2
        return [first, first - np.pi * np.sign(first - straight)]

    def clear(self, side, position, yaw, gap, skip):
        """True if the arm reaches this pose and touches nothing but the skipped body."""
        plan, joints, model = self.robot.plan, self.robot.joints[side], self.env.model
        plan.qpos[:] = self.env.data.qpos
        starts = [[turn, 1.6, 1.6, -0.4, 0, wrist] for wrist in (0, 1.5, -1.5) for turn in (-0.4 * SIDES[side], -1.2 * SIDES[side], 0.4 * SIDES[side])]
        for start in starts:
            plan.qpos[joints] = start
            if self.robot.solve(side, position, np.array([0, 0, yaw])) is not None:
                break
        else:
            return False
        plan.qpos[self.robot.fingers[side]] = gap / 2
        mujoco.mj_fwdPosition(model, plan)
        for contact in plan.contact[:plan.ncon]:
            bodies = model.geom_bodyid[contact.geom]
            mine = [model.body(body).name.startswith(f"{side}_") for body in bodies]
            if any(mine) and not all(mine) and contact.dist < -0.0002 and bodies[mine.index(False)] != skip:
                return False
        return True

    def grips(self, i, part, drop):
        """Grips of loose part i that also have room where the part must go, at the height of the drop."""
        low, high = self.env.extent[part["type"]]
        turn, spot = self.env.body_pose(i)
        spot, goal = CORNER + spot * STUD, CORNER + part["move"] * STUD
        body = self.env.model.body(f"loose{i}").id
        for axis in np.argsort((high - low)[:2]):
            gap, length = (high - low)[axis] * STUD, (high - low)[1 - axis]
            if gap > 0.085:
                continue
            for offset in sorted(np.arange(-length / 2 + 0.45, length / 2 - 0.44, 0.25), key=abs):
                for up in (0.0125, 0.0145, 0.0185):  # lower fingertips touch the surface below and take the force of the press
                    if up > 0.0125 and up - 0.0095 > (high - low)[2] * STUD - 0.006:
                        continue
                    middle, along = (low + high) / 2 * [1, 1, 0], offset * np.eye(3)[1 - axis]
                    side = "left" if spot[1] > 0 else "right"
                    here = spot + turn @ (middle + along) * STUD + [0, 0, up]
                    angle = lambda frame: np.arctan2(*(frame @ np.eye(3)[axis])[1::-1])
                    for flip in (1, -1) if part["type"] in SYMMETRIC else (1,):  # a symmetric part also fits after a half turn
                        there = goal + part["turn"] @ (middle + flip * along) * STUD + [0, 0, up + drop]
                        for a, b in itertools.product(self.yaws(side, here, angle(turn)), self.yaws(side, there, angle(part["turn"]))):
                            if np.cos(a - angle(turn) - b + angle(part["turn"])) * flip < 0.9:
                                continue
                            if all(self.clear(side, there + [0, 0, lift], b, gap + 0.008, None) for lift in (0.0005, 0.01, 0.02, 0.03)) and self.clear(side, here, a, gap + 0.012, body):
                                return side, here, a, there, b, gap
        return None

    def travel(self, part, there):
        """A height of the gripper at which the held part passes above the build."""
        tops = [(self.env.points(self.env.goal[i]["type"])[0][:, :3] @ turn.T + move)[:, 2].max(initial=move[2]) for i, (turn, move) in self.env.fixed.items()]
        return max(there[2], CORNER[2] + max(tops, default=0) * STUD + there[2] - CORNER[2] - part["move"][2] * STUD) + ABOVE / 3

    def place(self, part):
        kinds = [i for i in range(sum(self.env.bags[:self.env.bag])) if i not in self.env.fixed and (self.env.goal[i]["type"], self.env.goal[i]["color"]) == (part["type"], part["color"])]
        kinds.sort(key=lambda i: self.env.body_pose(i)[1][1] * STUD + CORNER[1] > 0 if part["move"][1] * STUD + CORNER[1] < 0 else self.env.body_pose(i)[1][1] * STUD + CORNER[1] < 0)
        found = next(((i, drop, *grip) for drop in (0, DROP) for i in kinds if (grip := self.grips(i, part, drop))), None)
        if not found:
            return "no grip"
        i, drop, side, here, a, there, b, gap = found
        self.act(side, here + [0, 0, ABOVE], a, -0.05)
        self.act(side, width=gap + 0.012 - self.robot.width(side))
        self.act(side, here, a, -0.05)
        high = self.travel(part, there)
        self.act(side, relative=[0, 0, high - self.robot.pose(side)[0][2]])
        self.act(side, [*there[:2], high], b)
        for up in (0.025, 0.01, 0.004):  # the part moves in the fingers when they close, so correct with its exact pose
            turn, spot = self.env.body_pose(i)
            error = np.arctan(np.divide(*(part["turn"] @ turn.T)[[1, 0], 0]))
            position, rpy = self.robot.pose(side)
            self.act(side, position + (part["move"] - spot) * STUD + [0, 0, up], b + (rpy[2] + error - b + np.pi) % (2 * np.pi) - np.pi)
        if not drop:
            self.act(side, relative=[0, 0, -self.press])
        self.act(side, width=0.004)
        self.act(side, relative=[0, 0, ABOVE / 2 + there[2] - min(there[2], self.robot.pose(side)[0][2])], width=0.06)
        if drop or i not in self.env.fixed:  # there is no room for the fingers beside the part, or the part is not completely on the studs, so press on it from above
            self.act(side, width=-0.05)
            top = self.env.extent[part["type"]][1, 2] * STUD
            self.act(side, [*(CORNER + part["move"] * STUD)[:2], self.robot.pose(side)[0][2]], self.yaws(side, there, b + np.pi / 2)[0])
            self.act(side, [*(CORNER + part["move"] * STUD)[:2], CORNER[2] + part["move"][2] * STUD + top + 0.0095 - self.press], self.yaws(side, there, b + np.pi / 2)[0])
            self.act(side, relative=[0, 0, ABOVE / 2 + self.press])
        self.act(side, [0.2, SIDES[side] * PARK, 0])

    def run(self):
        self.end = None
        for side in SIDES:
            self.act(side, relative=[0, 0, 0])
        for part in self.env.goal:
            problem = self.place(part)
            if self.end or self.env.correct() < len(self.env.fixed) or len(self.env.fixed) <= self.env.goal.index(part):
                break
        return self.end or f"stopped at part {len(self.env.fixed)}, {problem or self.env.events[-2:]}"


def run(job):
    out, name, seed = job
    episode = Episode(name, seed, f"{out}/{name}/{seed:03d}")
    episode.env.robot.film, episode.limit = None, 9999
    end = Builder(episode).run()
    if not episode.record["end"]:
        episode.write(end)
    errors = [event["aside_cm"] for event in getattr(episode.env, "events", []) if event["event"] == "join"]
    episode.env.close()
    return name, seed, end, episode.env.correct(), len(episode.env.goal), len(episode.record["turns"]), f"aside max {max(errors, default=0)}"


if __name__ == "__main__":
    jobs = [(sys.argv[1], name, seed) for name in sys.argv[2].split(",") for seed in range(int(sys.argv[3]))]
    with multiprocessing.get_context("spawn").Pool(4, maxtasksperchild=1) as pool:
        for row in pool.imap_unordered(run, jobs):
            print(*row, flush=True)
