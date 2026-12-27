"""The forces in a build. Each part is rigid. Each stud touches the walls and tubes of its hole at 3 or 4 points.

A stud is a little too large for its hole, so each point pushes with PRELOAD. A point is a spring, and friction holds it until
the load is more than FRICTION times the push. Then it slips. The bottom of a part can also push on the part below.
The stiffness, friction and preload are the values that BrickSim fitted to real bricks (Wen et al. 2026, breakage.cppm).
"""
import numpy as np

STIFF, FACE = 1 / 6.7e-5, 1 / 6.7e-6  # N/m for one point
FRICTION, PRELOAD = 0.2, 3.5
SLIP = 0.0005  # m, a build with a larger slip comes apart


def hole_points(cells):
    """For each hole of a part (cell numbers), the directions in which a stud touches a wall or a tube."""
    have, found = set(map(tuple, cells)), []
    for x, y in cells:
        tubes = [(a, b) for a in (1, -1) for b in (1, -1) if {(x + a, y), (x, y + b), (x + a, y + b)} <= have]
        walls = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not tubes or (x + a, y + b) not in have]
        found.append(np.array(tubes + walls, float) / np.linalg.norm(tubes + walls, axis=1)[:, None])
    return found


class Studs:
    """joints: rows (upper part, lower part, stud position, stud axis, directions of the points). Part -1 is the plate. The pitch is the distance between two studs. Units are SI."""

    def __init__(self, centers, joints, pitch=0.008):
        self.count, self.centers, self.joints = len(centers), np.asarray(centers, float), joints
        self.reach = 0.01  # rotations are in units of 1 rad / reach
        self.joint = np.repeat(np.arange(len(joints)), [len(joint[4]) + 4 for joint in joints])
        upper, lower, spots, normals, sides, axes, faces = [], [], [], [], [], [], []
        for up, low, spot, axis, directions in joints:
            for n in directions:
                upper.append(up), lower.append(low), spots.append(spot + pitch * (0.3 * n + 0.11 * axis)), normals.append(n), sides.append(np.cross(axis, n)), axes.append(axis), faces.append(False)
            for a in (1, -1):
                for b in (1, -1):  # the corners of the cell, where the bottom of the upper part pushes on the lower part
                    one = directions[-1]
                    upper.append(up), lower.append(low), spots.append(spot + pitch / 2 * (a * one + b * np.cross(axis, one))), normals.append(axis), sides.append(one), axes.append(np.cross(axis, one)), faces.append(True)
        self.upper, self.lower, self.face = np.array(upper), np.array(lower), np.array(faces)
        frame = np.stack([normals, sides, axes], 1)
        spots = np.array(spots)
        lever = lambda part: np.where(part[:, None] < 0, 0, spots - self.centers[part])
        self.up = np.concatenate([frame, np.cross(lever(self.upper)[:, None], frame) / self.reach], 2)
        self.low = -np.concatenate([frame, np.cross(lever(self.lower)[:, None], frame) / self.reach], 2)
        self.slip = np.zeros((len(spots), 2))
        self.move = np.zeros((self.count + 1, 6))

    def forces(self, move, push=None):
        """The push, the friction and the stiffness of each point for the given moves of the parts."""
        gap = np.einsum("pij,pj->pi", self.up, move[self.upper]) + np.einsum("pij,pj->pi", self.low, move[self.lower])
        normal = np.where(self.face, np.maximum(0, -FACE * gap[:, 0]), np.maximum(0, PRELOAD - STIFF * gap[:, 0]))
        limit = np.where(self.face, 0, FRICTION * (normal if push is None else push))
        trial = STIFF * (gap[:, 1:] - self.slip)
        size = np.linalg.norm(trial, axis=1) + 1e-12
        scale = np.minimum(1, limit / size)
        stiff = np.zeros((len(gap), 3, 3))
        stiff[:, 0, 0] = np.where(normal > 0, np.where(self.face, FACE, STIFF), 0)
        line = trial / size[:, None]
        hold = STIFF * (scale[:, None, None] * np.eye(2) - np.where(scale < 1, scale, 0)[:, None, None] * line[:, :, None] * line[:, None])
        stiff[:, 1:, 1:] = np.where(self.face[:, None, None], 0, hold)
        return normal, np.c_[-normal, trial * scale[:, None]], stiff, np.where(limit > 0, size / np.maximum(limit, 1e-12), 0), gap

    def solve(self, loads, steps=60, tolerance=1e-4):
        """Find the moves where the studs carry the loads (force and torque on each part). Return the largest load of a point relative to its limit, or None if the build comes apart."""
        n, load = self.count, np.zeros((self.count + 1, 6))
        load[:n] = loads
        load[:n, 3:] /= self.reach
        move, push = self.move.copy(), None
        for step in range(steps):
            normal, force, stiff, use, gap = self.forces(move, push)
            rest = load.copy()
            np.add.at(rest, self.upper, -np.einsum("pij,pi->pj", self.up, force))
            np.add.at(rest, self.lower, -np.einsum("pij,pi->pj", self.low, force))
            rest[n] = 0
            settled = push is not None and np.abs(normal - push).max() < 1e-2
            if np.abs(rest).max() < tolerance and settled:
                break
            push = normal
            matrix = np.zeros((n + 1, n + 1, 6, 6))
            for a, one in ((self.upper, self.up), (self.lower, self.low)):
                half = np.einsum("pki,pkl->pil", one, stiff)
                for b, two in ((self.upper, self.up), (self.lower, self.low)):
                    np.add.at(matrix, (a, b), half @ two)
            whole = matrix[:n, :n].transpose(0, 2, 1, 3).reshape(6 * n, 6 * n)
            whole[np.diag_indices(6 * n)] += 1e-3
            change = np.linalg.solve(whole, rest[:n].ravel()).reshape(n, 6)
            change *= min(1, 0.0003 / np.abs(change).max())
            move[:n] += change
        slid = np.where(self.face[:, None], 0, np.maximum(0, 1 - 1 / np.maximum(use, 1e-9))[:, None] * (gap[:, 1:] - self.slip))
        self.steps, self.left, self.slid = step, np.abs(rest).max(), np.linalg.norm(slid, axis=1)
        self.move, self.push, self.use = move, normal, use
        if self.left > 0.01 or self.slid.max() > SLIP:
            return None
        self.force = force
        return float(use.max())

    def loose(self):
        """After a solve that returned None: the parts that are no longer attached to the plate (or to part 0, if no part is on the plate)."""
        least = np.full(len(self.joints), np.inf)
        np.minimum.at(least, self.joint[~self.face], self.slid[~self.face])
        links = [joint[:2] for joint, slid in zip(self.joints, least) if slid <= SLIP]
        seen, wave = set(), [-1 if any(-1 in joint[:2] for joint in self.joints) else 0]
        while wave:
            here = wave.pop()
            seen.add(here)
            wave += [b if a == here else a for a, b in links if here in (a, b) and (b if a == here else a) not in seen]
        return set(range(self.count)) - seen
