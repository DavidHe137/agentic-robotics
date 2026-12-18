"""DROID episodes -> native keyframe episodes (the same actions-only format as demo_keyframes.py, for SFT).

python droid_bank.py OUT SHARD [SHARD ...]   (shard numbers of droid/1.0.1, 0-2047)

Keeps successful episodes with a language instruction. Keyframes: every gripper switch, a waypoint every STRIDE steps
(15 Hz, so 1 s) in between, and NEAR steps before each switch. Each keyframe becomes a target (tool pose, gripper change):
the replay's arm action is the delta from the shown pose to the target's x, y, z, yaw (roll and pitch held), then a
gripper-only action at switches. Frames: exterior_image_1_left as agentview, wrist_image_left as wrist, saved at 320x180.
DROID's pose is the end effector in the robot base frame (m, extrinsic xyz Euler = PEAR's fixed-axis RPY); gripper
position 0 open .. 1 closed (Robotiq 2F-85), shown as width 8 * (1 - g) cm.
"""
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image
from tfrecord import example_pb2
from tfrecord.reader import tfrecord_iterator

URL = "https://storage.googleapis.com/gresearch/robotics/droid/1.0.1/droid_101-train.tfrecord-{:05d}-of-02048"
STRIDE = int(os.environ.get("STRIDE", 15))
NEAR = [int(d) for d in os.environ.get("NEAR", "4,8").split(",") if d]
GRIP_SETTLE = 6  # steps after a switch before the frame shown for the gripper action (the fingers take ~0.4 s)
MAX_ACTIONS = 38  # the harness allows 40 rounds


def keyframes(closed):
    switches = [t for t in range(1, len(closed)) if closed[t] != closed[t - 1]]
    keys, start = [], 0
    for end in switches + [len(closed) - 1]:
        keys += list(range(start + STRIDE, end, STRIDE)) + [end]
        start = end
    keys += [t - d for t in switches for d in NEAR if t - d > 0]
    return sorted(set(keys)), set(switches)


def pose(cp, g, t):
    x, y, z, roll, pitch, yaw = cp[t]
    return {k: round(float(v), 3) for k, v in zip(("x", "y", "z", "roll", "pitch", "yaw", "width"), (x * 100, y * 100, z * 100, roll, pitch, yaw, 8.0 * (1 - g[t])))}


def convert(rec, out, name):
    ex = example_pb2.Example()
    ex.ParseFromString(rec)
    f = ex.features.feature
    path = f["episode_metadata/file_path"].bytes_list.value[0].decode()
    instr = f["steps/language_instruction"].bytes_list.value[0].decode().strip()
    if "/success/" not in path or not instr:
        return None
    T = len(f["steps/is_first"].int64_list.value)
    cp = np.array(f["steps/observation/cartesian_position"].float_list.value).reshape(T, 6)
    g = np.array(f["steps/observation/gripper_position"].float_list.value)
    closed = [False]
    for x in g[1:]:  # hysteresis, so noise near 0.5 is not a switch
        closed.append(closed[-1] or x > 0.6 if not closed[-1] else x > 0.4)
    keys, switches = keyframes(closed)
    targets, frames = [], [0]
    for t in keys:
        grip = (-8.0 if closed[t] else 8.0) if t in switches else None
        targets.append((pose(cp, g, t), grip))
        frames.append(t)
        if grip:
            frames.append(min(t + GRIP_SETTLE, T - 1))
    if len(frames) - 1 > MAX_ACTIONS or not any(closed):
        return None
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    cams = {"agentview": f["steps/observation/exterior_image_1_left"].bytes_list.value,
            "wrist": f["steps/observation/wrist_image_left"].bytes_list.value}
    for i, t in enumerate(frames):
        for cam, jpgs in cams.items():
            open(f"{d}/{i:02d}_{cam}.jpg", "wb").write(jpgs[t])
    obs = [pose(cp, g, t) for t in frames]
    return {"droid": d, "instruction": instr, "source": path, "steps": T, "actions": len(frames) - 1,
            "obs": obs, "targets": targets, "success": True}


def main():
    out, shards = sys.argv[1], [int(s) for s in sys.argv[2:]]
    os.makedirs(out, exist_ok=True)
    for s in shards:
        tmp = f"/tmp/droid_{s}.tfrecord"
        subprocess.run(["curl", "-sfL", "--retry", "3", "-o", tmp, URL.format(s)], check=True)
        n = kept = 0
        for i, rec in enumerate(tfrecord_iterator(tmp)):
            n += 1
            row = convert(rec, out, f"s{s:04d}_e{i:02d}")
            if row:
                kept += 1
                with open(f"{out}/bank.jsonl", "a") as fh:
                    fh.write(json.dumps(row) + "\n")
        os.remove(tmp)
        print(json.dumps({"shard": s, "episodes": n, "kept": kept}), flush=True)


if __name__ == "__main__":
    main()
