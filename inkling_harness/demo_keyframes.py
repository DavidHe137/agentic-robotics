import json
import math
import os
import sys

import h5py
import numpy as np

sys.path.insert(0, os.environ["PEAR_ROOT"])
from pear.envs.libero.controller import MotionController  # noqa: E402
from pear.envs.libero.env import LiberoEnv  # noqa: E402

LiberoEnv.MAX_STEP_N_BY_SUITE = {**LiberoEnv.MAX_STEP_N_BY_SUITE, "libero_90": 400}
STRIDE = int(os.environ.get("STRIDE", 15))
NEAR = [int(d) for d in os.environ.get("NEAR", "4,8").split(",") if d]
ARM = MotionController.SCHEMA["arm"]
SEEN = ("x", "y", "z", "yaw")


def pear_state(scene, flat_state):
    scene.set_init_state(flat_state)
    return MotionController._measured_quantities(scene, scene.env._get_observations(force_update=True))


def keyframes(grip):
    switches = [t for t in range(1, len(grip)) if np.sign(grip[t]) != np.sign(grip[t - 1])]
    keys, start = [], 0
    for end in switches + [len(grip) - 1]:
        keys += list(range(start + STRIDE, end, STRIDE)) + [end]
        start = end
    keys += [t - d for t in switches for d in NEAR if t - d > 0]
    return sorted(set(keys)), set(switches)


def action_to(target, cur, grip=None):
    if grip is not None:
        return {"arm": {q: 0.0 for q in ARM}, "gripper": {"width": grip}}
    arm = {q: 0.0 if q not in SEEN else round(target[q] - cur[q], 1) if q in "xyz" else round((target[q] - cur[q] + math.pi) % (2 * math.pi) - math.pi, 2) for q in ARM}
    return {"arm": arm, "gripper": {"width": 0.0}}


def replay(scene, init_state, targets, budget):
    scene.reset()
    scene.set_init_state(init_state)
    for _ in range(LiberoEnv.STABILIZATION_STEP_N):
        obs, _, _, _ = scene.step(LiberoEnv.STABILIZATION_ACTION)
    used = 0
    for pose, grip in targets:
        for a in [action_to(pose, MotionController._measured_quantities(scene, obs))] + ([action_to(pose, None, grip)] if grip else []):
            obs, acts, _, done, outcome = MotionController(scene, obs, a).move(budget - used)
            used += len(acts)
            if done:
                return outcome == "done", used
    return False, used


def main():
    path, suite, task_id, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    first, n = int(sys.argv[5]), int(sys.argv[6])
    env = LiberoEnv(suite, task_id, 0)
    env._open_scene()
    budget = LiberoEnv.MAX_STEP_N_BY_SUITE[suite]
    f = h5py.File(path)
    os.makedirs(out, exist_ok=True)
    for i in range(first, first + n):
        demo = f["data"][f"demo_{i}"]
        states, grip = demo["states"][()], demo["actions"][:, 6]
        keys, switches = keyframes(grip)
        targets = [(pear_state(env.scene, states[t]), (-8.0 if grip[t] > 0 else 8.0) if t in switches else None) for t in keys]
        ok, used = replay(env.scene, states[0], targets, budget)
        np.save(f"{out}/init_{i}.npy", states[0])
        row = {"demo": i, "suite": suite, "task_id": task_id, "success": ok, "replay_steps": used, "demo_steps": len(grip),
               "init": f"{os.path.abspath(out)}/init_{i}.npy", "targets": targets}
        with open(f"{out}/demos.jsonl", "a") as fh:
            fh.write(json.dumps(row) + "\n")
        print(json.dumps({k: v for k, v in row.items() if k != "targets"}), flush=True)


if __name__ == "__main__":
    main()
