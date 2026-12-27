import json
import multiprocessing
import sys

import numpy as np

from env import HEIGHT, PLATE_CORNER, PLATE_HEIGHT, STUD, TABLE, center, wrap
from episode import ARM, Episode
from robot import SIDES, SPACING

HIGH, PARK, CLEAR = TABLE + 0.12, 0.27, 0.12
MIDDLE = np.pi / 2


def best_turn(side, target, yaw, turn):
    straight = MIDDLE + np.arctan2(target[1] - SIDES[side] * SPACING / 2, target[0])
    return wrap(yaw + turn - straight, np.pi) - wrap(yaw - straight, 2 * np.pi)


def builder(env):
    robot, layer = env.robot, len(env.attached)
    pose = {side: robot.pose(side) for side in SIDES}
    down = {side: np.array([0, 0, 0, *(np.array([0, 0, pose[side][1][2]]) - pose[side][1])]) for side in SIDES}
    still = lambda: {side: np.zeros(6) for side in SIDES}
    if max(np.abs(turn).max() for turn in down.values()) > 0.05:
        return down, {}
    wanted = env.tower[1 if env.level <= 2 else layer]
    goal = np.array([*(PLATE_CORNER + center(wanted) * STUD), TABLE + PLATE_HEIGHT + HEIGHT * (wanted["layer"] * (env.level > 2) + 0.5)])
    goal_yaw = 0 if wanted["along"] == "x" else 90
    moves = still()
    for side, sign in SIDES.items():
        position = pose[side][0]
        if side not in robot.closed and abs(position[1]) < PARK - 0.01:
            moves[side][:3] = [0, 0, HIGH - position[2]] if position[2] < HIGH - 0.01 else [0.25 - position[0], sign * PARK - position[1], 0]
    if any(moves[side].any() and abs(pose[side][0][1]) < CLEAR for side in SIDES):
        return moves, {}
    if not robot.closed:
        free = [i for i in range(len(env.colors)) if i not in env.locked and env.colors[i] == wanted["color"]]
        i = min(free, key=lambda i: min(np.linalg.norm(env.pose(i)[0] - pose[side][0]) for side in SIDES))
        brick, yaw, _ = env.pose(i)
        side = "left" if brick[1] > 0 else "right"
        position, turn = pose[side][0], best_turn(side, brick, pose[side][1][2], np.radians(yaw) + MIDDLE - pose[side][1][2])
        moves[side] = np.zeros(6)
        if np.linalg.norm((brick - position)[:2]) > 0.005 or abs(turn) > 0.05:
            moves[side][:3], moves[side][5] = [*(brick - position)[:2], HIGH - position[2]], turn
        else:
            moves[side][:3] = brick + [0, 0, 0.002] - position
            return moves, {side: -0.08}
        return moves, {}
    side = next(iter(robot.closed))
    position = pose[side][0]
    if robot.width(side) < 0.025:
        moves[side][2] = 0.08
        return moves, {side: 0.095}
    i = min((i for i in range(len(env.colors)) if i not in env.locked), key=lambda i: np.linalg.norm(env.pose(i)[0] - position))
    brick, yaw, _ = env.pose(i)
    turn = best_turn(side, goal, pose[side][1][2], np.radians(goal_yaw - yaw))
    if np.linalg.norm((goal - brick)[:2]) > 0.002 or abs(turn) > 0.03:
        if brick[2] < goal[2] + 0.03:
            moves[side][2] = HIGH - position[2]
        else:
            moves[side][:2], moves[side][5] = (goal - brick)[:2], turn
        return moves, {}
    moves[side][:3] = goal + [0, 0, 0.001] - brick
    return moves, {side: 0.02}


def run(job):
    out, level, seed = job
    episode = Episode(level, seed, f"{out}/level{level}/{seed:03d}")
    episode.env.robot.film, result = None, None
    while not result and [bool(turn["observation"].startswith(("Nothing", "Something"))) for turn in episode.record["turns"][-3:]] != [True] * 3:
        moves, widths = builder(episode.env)
        action = {f"{side}_arm": dict(zip(ARM, [*(100 * moves[side][:3]).round(1), *moves[side][3:].round(2)])) for side in SIDES}
        action |= {f"{side}_gripper": {"width": round(100 * widths.get(side, 0), 1)} for side in SIDES}
        result = episode.act(f"```json\n{json.dumps(action)}\n```")
    if not result:
        episode.write("three problems")
    episode.env.close()
    return level, seed, result, episode.record["correct"], len(episode.record["turns"]), sum(bool(turn["observation"].startswith(("Nothing", "Something"))) for turn in episode.record["turns"])


if __name__ == "__main__":
    jobs = [(sys.argv[1], level, seed) for level in map(int, sys.argv[2].split(",")) for seed in range(int(sys.argv[3]))]
    with multiprocessing.get_context("spawn").Pool(4, maxtasksperchild=1) as pool:
        for row in pool.imap_unordered(run, jobs):
            print(*row, flush=True)
