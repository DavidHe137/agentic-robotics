import json
import multiprocessing
import sys

import numpy as np

from env import HEIGHT, PLATE_CORNER, PLATE_HEIGHT, STUD, center, wrap
from episode import Episode


def builder(env):
    tool, layer = env.tool(), len(env.attached)
    wanted = env.tower[1 if env.level <= 2 else layer]
    goal = np.array([*(PLATE_CORNER + center(wanted) * STUD), PLATE_HEIGHT + HEIGHT * (wanted["layer"] * (env.level > 2) + 0.5)])
    goal_yaw = 0 if wanted["along"] == "x" else 90
    if env.gripper == "open":
        if min([np.linalg.norm(env.pose(i)[0] - tool) for i in env.locked], default=1) < 0.04:
            return [0, 0, 0.08], 0, 0
        i = min((i for i in range(len(env.colors)) if i not in env.locked and env.colors[i] == wanted["color"]), key=lambda i: np.linalg.norm(env.pose(i)[0] - tool))
        brick, yaw, _ = env.pose(i)
        turn = np.radians(wrap(yaw, 180)) - env.yaw()
        turn -= np.pi * np.round(turn / np.pi) if abs(env.yaw() + turn - np.pi * np.round(turn / np.pi)) < 1.6 else 0
        if np.linalg.norm((brick - tool)[:2]) > 0.01 or abs(turn) > 0.07:
            return np.array([*brick[:2], 0.12]) - tool, turn, 0
        return brick + [0, 0, 0.003] - tool, 0, -8
    if env.width() < 0.025:
        return [0, 0, 0.08], 0, 8
    i = min((i for i in range(len(env.colors)) if i not in env.locked), key=lambda i: np.linalg.norm(env.pose(i)[0] - tool))
    brick, yaw, _ = env.pose(i)
    turn = np.radians(wrap(goal_yaw - yaw, 180))
    turn -= np.pi * np.sign(turn) if abs(env.yaw() + turn) > 1.6 else 0
    if np.linalg.norm((goal - brick)[:2]) > 0.003 or abs(turn) > 0.05:
        if brick[2] < goal[2] + 0.04:
            return [0, 0, goal[2] + 0.06 - brick[2]], 0, 0
        return [*(goal - brick)[:2], 0], turn, 0
    return [*(goal - brick)[:2], goal[2] - brick[2] + 0.001], 0, 8


def run(job):
    out, level, seed = job
    episode = Episode(level, seed, f"{out}/{level}/{seed:03d}")
    result = None
    while not result:
        (x, y, z), yaw, width = builder(episode.env)
        action = {"arm": {"x": round(100 * x, 1), "y": round(100 * y, 1), "z": round(100 * z, 1), "yaw": round(yaw, 2)}, "gripper": {"width": width}}
        result = episode.act(f"```json\n{json.dumps(action)}\n```")
    episode.env.close()
    return level, seed, result, episode.record["correct"], len(episode.record["turns"])


if __name__ == "__main__":
    jobs = [(sys.argv[1], level, seed) for level in map(int, sys.argv[2].split(",")) for seed in range(int(sys.argv[3]))]
    with multiprocessing.get_context("spawn").Pool(4, maxtasksperchild=1) as pool:
        for row in pool.imap_unordered(run, jobs):
            print(*row, flush=True)
