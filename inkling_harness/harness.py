"""One LIBERO episode of Inkling 2 Mini (Tinker sampling API) under a configurable prompt/observation/action harness.

The simulator is PEAR's LIBERO process (pear/envs/libero, MotionController, 180-degree frames) through
HarnessLiberoEnv, which adds a grasp signal and the agentview calibration. Everything the model sees and every
action format is decided here, by the variant config (see variants.py).

Runs inside the Modal container (modal_app.py); `python harness.py --fake` exercises it without the model.
"""

from __future__ import annotations

import json
import math
import os
import pickle
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

PEAR_ROOT = Path(os.environ.get("PEAR_ROOT", "/opt/pear"))
sys.path.insert(0, str(PEAR_ROOT))

from pear.agent_loop.protocol import InvalidAction, JsonBlockProtocol  # noqa: E402
from pear.envs.libero.controller import MotionController  # noqa: E402
from pear.envs.libero.env import LiberoEnv  # noqa: E402
from pear.sim.schemas import ServerContext  # noqa: E402

import prompts  # noqa: E402

MODEL = os.environ.get("INKLING_MODEL", "thinkingmachines/Inkling-2-Mini:peft:65536:free")
TOKENIZER_MODEL = "thinkingmachines/Inkling-2-Mini"
CONTEXT_LIMIT = 65536
FRAME = LiberoEnv.FRAME_SIZE  # 512
# Inkling 2 special tokens (from the tml_v0 renderer): a model turn's thinking ends with END_MESSAGE, then the text
# message starts with MESSAGE_MODEL CONTENT_TEXT
END_MESSAGE, MESSAGE_MODEL, CONTENT_TEXT = 200010, 200001, 200004
# what the forced answer starts with, per action format (the model completes it)
FORCE_PREFILL = {"delta_json": "Thinking budget reached; acting on my best estimate.\n\n```json\n",
                 "abs_json": "Thinking budget reached; acting on my best estimate.\n\n```json\n",
                 "compact": "Thinking budget reached; acting on my best estimate.\n\nMOVE ",
                 "chunk": "Thinking budget reached; acting on my best estimate.\n\nMOVE ",
                 "point_depth": "Thinking budget reached; acting on my best estimate.\n\nPOINT ",
                 "point": "Thinking budget reached; acting on my best estimate.\n\nPOINT "}
FORCE_DEFAULT = "Thinking budget reached; acting on my best estimate. Action line:\n"


# ------------------------------------------------------------------------------------------------------------------
# simulator
# ------------------------------------------------------------------------------------------------------------------
class Sim:
    def __init__(self, env_args: dict[str, Any], log_dir: Path) -> None:
        from pear.envs.libero.harness_env import HarnessLiberoEnv

        self.env_args = env_args
        self.history: list[list[float]] = []
        log_dir.mkdir(parents=True, exist_ok=True)
        config = {"env_class": "pear.envs.libero.harness_env.HarnessLiberoEnv", "log_dir": str(log_dir)}
        [self.process], _ = HarnessLiberoEnv.setup_env(ServerContext(config, log_dir, [], print))
        self.process.start()
        if not self.process.wait_ready(LiberoEnv.START_TIMEOUT_S):
            raise RuntimeError(f"simulator failed to start; see {self.process.log_path}")

    def call(self, action: dict[str, Any] | None) -> dict[str, Any]:
        request = {"env_args": self.env_args, "history": self.history, "action": action}
        result = pickle.loads(self.process.call(request, LiberoEnv.ROLLOUT_TIMEOUT_S))
        if "error" in result:
            raise RuntimeError(f"simulator error: {result['error']}")
        self.history.extend(result["actions"])
        return result

    def close(self) -> None:
        try:
            self.process.close()
            self.process.wait_or_kill(30)
        except Exception:
            pass


# ------------------------------------------------------------------------------------------------------------------
# geometry: agentview calibration (frames shown to the model are rotated 180 degrees)
# ------------------------------------------------------------------------------------------------------------------
class Calib:
    def __init__(self, ex: dict[str, Any]) -> None:
        self.K = np.array(ex["K"])
        self.cam_pose = np.array(ex["cam_pose"])  # camera -> world
        self.w2p = np.array(ex["world_to_pixel"])
        self.w2p_wrist = np.array(ex["wrist_world_to_pixel"]) if ex.get("wrist_world_to_pixel") else None
        self.base_pos = np.array(ex["base_pos"])
        self.base_rot = np.array(ex["base_rot"])
        self.display_scale = 1.0  # agentview as shown / 512
        tz = ex.get("table_z_world")
        self.table_z_cm = None if tz is None else float((self.base_rot.T @ (np.array([0, 0, tz]) - self.base_pos))[2] * 100)

    def base_to_world(self, p_cm: np.ndarray) -> np.ndarray:
        return self.base_pos + self.base_rot @ (np.asarray(p_cm) / 100.0)

    def project(self, p_cm) -> tuple[float, float, float]:
        """base-frame point (cm) -> displayed agentview pixel (u right, v down) and depth (m)."""
        pw = np.append(self.base_to_world(p_cm), 1.0)
        q = self.w2p @ pw
        u, v = q[0] / q[2], q[1] / q[2]
        # robosuite's matrix gives pixels of the vertically flipped observation; the displayed frame is the
        # observation rotated 180 degrees, i.e. that image mirrored left-right
        return FRAME - 1 - u, v, float(q[2])

    def project_wrist(self, p_cm, w2p_wrist) -> tuple[float, float, float]:
        q = np.array(w2p_wrist) @ np.append(self.base_to_world(p_cm), 1.0)
        return FRAME - 1 - q[0] / q[2], q[1] / q[2], float(q[2])

    def drop_lines(self, p_cm, w2p_wrist) -> dict[str, list]:
        """Pixels of the vertical segment from the tool point down to the table, in both cameras."""
        z0 = self.table_z_cm if self.table_z_cm is not None else 0.0
        zs = np.linspace(p_cm[2], z0, 12)
        pts = [[p_cm[0], p_cm[1], z] for z in zs]
        out = {"agentview": [self.project(p)[:2] for p in pts]}
        if w2p_wrist is not None:
            out["wrist"] = [self.project_wrist(p, w2p_wrist)[:2] for p in pts if self.project_wrist(p, w2p_wrist)[2] > 0.01]
        return out

    def px_per_cm(self, p_cm) -> float:
        _, _, depth = self.project(p_cm)
        return float(self.K[0, 0] / (depth * 100.0))

    def point_3d(self, u_disp: float, v_disp: float, depth: np.ndarray) -> np.ndarray:
        """displayed agentview pixel -> the base-frame point (cm) of the surface seen there, from the depth map."""
        u_disp, v_disp = u_disp / self.display_scale, v_disp / self.display_scale
        u, v = FRAME - 1 - u_disp, v_disp  # pixel in the vertically flipped observation (the matrices' convention)
        ui, vi = int(round(min(max(u, 0), FRAME - 1))), int(round(min(max(v, 0), FRAME - 1)))
        # the raw depth buffer is the unflipped observation: row FRAME-1-v
        d = float(np.median(depth[max(0, FRAME - 1 - vi - 1):FRAME - vi + 1, max(0, ui - 1):ui + 2]))
        p_cam = d * (np.linalg.inv(self.K) @ np.array([u, v, 1.0]))
        p_w = self.cam_pose[:3, :3] @ p_cam + self.cam_pose[:3, 3]
        return self.base_rot.T @ (p_w - self.base_pos) * 100.0

    def unproject(self, u_disp: float, v_disp: float, z_cm: float) -> np.ndarray:
        """displayed agentview pixel + a base-frame height (cm) -> base-frame point (cm) on that horizontal plane."""
        u_disp, v_disp = u_disp / self.display_scale, v_disp / self.display_scale
        u, v = FRAME - 1 - u_disp, v_disp
        d_cam = np.linalg.inv(self.K) @ np.array([u, v, 1.0])
        R, o = self.cam_pose[:3, :3], self.cam_pose[:3, 3]
        d_w = R @ d_cam
        # base-frame z of o + s d_w equals z_cm
        o_b = self.base_rot.T @ (o - self.base_pos)
        d_b = self.base_rot.T @ d_w
        if abs(d_b[2]) < 1e-9:
            raise ValueError("ray parallel to the plane")
        s = (z_cm / 100.0 - o_b[2]) / d_b[2]
        return (o_b + s * d_b) * 100.0


def estimate_table_z(depth: np.ndarray, calib: "Calib") -> float | None:
    """The table plane's height (base frame, cm): the most common height among depth points in front of the robot."""
    H = FRAME
    rr, cc = np.meshgrid(np.arange(0, H, 4), np.arange(0, H, 4), indexing="ij")
    d = depth[rr, cc].astype(np.float64)
    rays = np.stack([cc.astype(float), (H - 1 - rr).astype(float), np.ones(rr.shape)], -1) @ np.linalg.inv(calib.K).T
    p_w = (rays * d[..., None]) @ calib.cam_pose[:3, :3].T + calib.cam_pose[:3, 3]
    p_b = (p_w - calib.base_pos) @ calib.base_rot * 100.0
    sel = (p_b[..., 0] > 20) & (p_b[..., 0] < 100) & (np.abs(p_b[..., 1]) < 45) & (np.abs(p_b[..., 2]) < 40)
    z = p_b[..., 2][sel]
    if z.size < 50:
        return None
    hist, edges = np.histogram(z, bins=np.arange(-40, 40.5, 0.5))
    k = int(np.argmax(hist))
    return float((edges[k] + edges[k + 1]) / 2)


def propose_objects(depth: np.ndarray, calib: "Calib", state: dict[str, Any], max_n: int = 12,
                    robot_mask: np.ndarray | None = None) -> list[dict[str, Any]]:
    """Table-top object proposals from the agentview depth map alone (an RGB-D perception module, no simulator
    state): points above the table, split at depth edges, connected components. Pixels are display coordinates."""
    step = 2
    H = FRAME
    rows = np.arange(0, H, step)
    cols = np.arange(0, H, step)
    rr, cc = np.meshgrid(rows, cols, indexing="ij")
    d = depth[rr, cc].astype(np.float64)
    u_cv, v_cv = cc.astype(np.float64), (H - 1 - rr).astype(np.float64)
    Kinv = np.linalg.inv(calib.K)
    rays = np.stack([u_cv, v_cv, np.ones_like(u_cv)], -1) @ Kinv.T
    p_cam = rays * d[..., None]
    R, t = calib.cam_pose[:3, :3], calib.cam_pose[:3, 3]
    p_w = p_cam @ R.T + t
    p_b = (p_w - calib.base_pos) @ calib.base_rot * 100.0  # base frame, cm
    tz = calib.table_z_cm if calib.table_z_cm is not None else 0.0
    z = p_b[..., 2]
    tool = np.array([state["arm"][k] for k in ("x", "y", "z")])
    horiz = np.hypot(p_b[..., 0] - tool[0], p_b[..., 1] - tool[1])
    mask = (z > tz + 0.7) & (z < tz + 35.0) & (p_b[..., 0] > 15.0)
    mask &= ~((horiz < 10.0) & (z > tool[2] - 4.0))  # the gripper and the arm above it
    if robot_mask is not None:
        rm = np.unpackbits(robot_mask)[: H * H].reshape(H, H).astype(bool)
        rm = rm[rr, cc]
        grown = rm.copy()  # grow by 2 cells so the arm's outline goes too
        for _ in range(2):
            g = grown.copy()
            g[1:, :] |= grown[:-1, :]
            g[:-1, :] |= grown[1:, :]
            g[:, 1:] |= grown[:, :-1]
            g[:, :-1] |= grown[:, 1:]
            grown = g
        mask &= ~grown
    # depth edges split touching objects
    gz = np.zeros_like(z, dtype=bool)
    gz[:-1, :] |= np.abs(np.diff(z, axis=0)) > 1.2
    gz[:, :-1] |= np.abs(np.diff(z, axis=1)) > 1.2
    mask &= ~gz
    try:
        from scipy import ndimage

        labels, n = ndimage.label(mask)
    except Exception:  # pure-python fallback
        labels = np.zeros(mask.shape, dtype=np.int32)
        n = 0
        for i0, j0 in zip(*np.nonzero(mask)):
            if labels[i0, j0]:
                continue
            n += 1
            stack = [(i0, j0)]
            labels[i0, j0] = n
            while stack:
                i, j = stack.pop()
                for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= a < mask.shape[0] and 0 <= b < mask.shape[1] and mask[a, b] and not labels[a, b]:
                        labels[a, b] = n
                        stack.append((a, b))
    comps = []
    for k in range(1, n + 1):
        sel = labels == k
        if int(sel.sum()) < 25:
            continue
        # display frame = raw observation rotated 180 degrees: display (u, v) = (H-1-col, H-1-row)
        comps.append([p_b[sel], (H - 1 - cc[sel]).astype(np.float64), (H - 1 - rr[sel]).astype(np.float64)])
    # a bowl's floor and its rim come out as two components with nearly the same center: merge those
    merged = True
    while merged:
        merged = False
        for i in range(len(comps)):
            for j in range(i + 1, len(comps)):
                ci, cj = np.median(comps[i][0][:, :2], 0), np.median(comps[j][0][:, :2], 0)
                lo_i, hi_i = np.percentile(comps[i][0][:, :2], [10, 90], axis=0)
                lo_j, hi_j = np.percentile(comps[j][0][:, :2], [10, 90], axis=0)
                inter = np.clip(np.minimum(hi_i, hi_j) - np.maximum(lo_i, lo_j), 0, None)
                area_i, area_j = np.prod(np.maximum(hi_i - lo_i, 0.5)), np.prod(np.maximum(hi_j - lo_j, 0.5))
                overlap = float(np.prod(inter)) / float(min(area_i, area_j))
                # and in the image: the parts of one bowl overlap on screen
                bi = (comps[i][1].min(), comps[i][2].min(), comps[i][1].max(), comps[i][2].max())
                bj = (comps[j][1].min(), comps[j][2].min(), comps[j][1].max(), comps[j][2].max())
                iw = max(0.0, min(bi[2], bj[2]) - max(bi[0], bj[0]))
                ih = max(0.0, min(bi[3], bj[3]) - max(bi[1], bj[1]))
                ai = max((bi[2] - bi[0]) * (bi[3] - bi[1]), 1.0)
                aj = max((bj[2] - bj[0]) * (bj[3] - bj[1]), 1.0)
                img_overlap = iw * ih / min(ai, aj)
                if np.hypot(*(ci - cj)) < 4.0 or overlap > 0.3 or img_overlap > 0.5:
                    comps[i] = [np.concatenate([comps[i][q], comps[j][q]]) for q in range(3)]
                    comps.pop(j)
                    merged = True
                    break
            if merged:
                break
    # small slivers (a bowl's front wall seen below its rim) join the nearest larger component within 9 cm
    small = [c for c in comps if len(c[0]) < 150]
    big = [c for c in comps if len(c[0]) >= 150]
    for c in small:
        cm = np.median(c[0][:, :2], 0)
        cu, cv = np.median(c[1]), np.median(c[2])
        # nearest in the image (the sliver touches its own object on screen), among those within 9 cm
        dists = [float(np.min(np.hypot(b[1] - cu, b[2] - cv))) if np.hypot(*(np.median(b[0][:, :2], 0) - cm)) < 9.0
                 else 1e9 for b in big]
        if dists and min(dists) < 40.0:
            k = int(np.argmin(dists))
            big[k] = [np.concatenate([big[k][q], c[q]]) for q in range(3)]
        else:
            big.append(c)
    comps = big
    objs = []
    sc = calib.display_scale
    for pts, u_d, v_d in comps:
        cnt = len(pts)
        top = float(np.percentile(pts[:, 2], 95))
        xs, ys = np.percentile(pts[:, 0], [5, 95]), np.percentile(pts[:, 1], [5, 95])
        ci = int(np.argmin((u_d - u_d.mean()) ** 2 + (v_d - v_d.mean()) ** 2))
        li, ri = int(np.argmin(u_d)), int(np.argmax(u_d))
        objs.append({
            "n_px": cnt, "top": top, "height": top - tz,
            "size": (float(xs[1] - xs[0]), float(ys[1] - ys[0])),
            "center": (float(u_d[ci]) * sc, float(v_d[ci]) * sc),
            "left": (float(u_d[li]) * sc, float(v_d[li]) * sc), "right": (float(u_d[ri]) * sc, float(v_d[ri]) * sc),
            "xyz": [float(np.median(pts[:, 0])), float(np.median(pts[:, 1])), top],
        })
    objs.sort(key=lambda o: -o["n_px"])
    objs = objs[:max_n]
    objs.sort(key=lambda o: (o["center"][1] // (60 * sc), o["center"][0]))  # reading order
    return objs


def assign_ids(objs, registry: list) -> list:
    """Keeps an object's number across turns: match by position to the objects seen before (within 5 cm)."""
    out = []
    used = set()
    for o in objs:
        best, bd = None, 5.0
        for i, prev in enumerate(registry):
            if i in used:
                continue
            dd = float(np.hypot(o["xyz"][0] - prev[0], o["xyz"][1] - prev[1]))
            if dd < bd:
                best, bd = i, dd
        if best is None:
            registry.append(list(o["xyz"]))
            best = len(registry) - 1
        else:
            registry[best] = list(o["xyz"])
        used.add(best)
        out.append({**o, "id": best + 1})
    out.sort(key=lambda o: o["id"])
    return out


def _oid(o, i):
    return o.get("id", i + 1)


def proposals_text(objs) -> str:
    if not objs:
        return "Objects detected from depth: none."
    lines = ["Objects detected from depth (numbered in agentview; #k can replace a pixel pair in any action, "
             "\"#k left\" / \"#k right\" are its left / right edge):"]
    for i, o in enumerate(objs):
        lines.append(f"#{_oid(o, i)}: center ({o['center'][0]:.0f}, {o['center'][1]:.0f}), top {o['height']:.1f} cm above the "
                     f"table, about {o['size'][0]:.0f} x {o['size'][1]:.0f} cm (x by y), left edge ({o['left'][0]:.0f}, "
                     f"{o['left'][1]:.0f}), right edge ({o['right'][0]:.0f}, {o['right'][1]:.0f})")
    return "\n".join(lines)


def draw_proposals(img: Image.Image, objs) -> Image.Image:
    from PIL import ImageFont

    img = img.copy()
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=max(14, img.size[0] // 40))
    except TypeError:
        font = ImageFont.load_default()
    for i, o in enumerate(objs):
        u, v = o["center"]
        label = f"#{_oid(o, i)}"
        box = d.textbbox((u, v), label, font=font, anchor="mm")
        d.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill=(0, 0, 0))
        d.text((u, v), label, fill=(255, 255, 0), font=font, anchor="mm")
    return img


def substitute_refs(answer: str, objs, registry=None, calib=None) -> tuple[str, dict]:
    """'#3 left' -> 'u v' of that edge, in the action line only (the last line naming an action); returns the text
    and {(u, v): top z} for the substituted pixels. An object not in the current list (hidden under the gripper or
    another object) falls back to its last known position."""
    tops = {}
    kws = list(re.finditer(r"\b(PICK|PLACE|POINT|MOVE|MARK|GRASP|ZOOM)\b", answer))
    if not kws:
        return answer, tops
    head, line = answer[: kws[-1].start()], answer[kws[-1].start():]

    def rep(m):
        k = int(m.group(1))
        match = [o for i, o in enumerate(objs or []) if _oid(o, i) == k]
        if not match and registry and calib is not None and 1 <= k <= len(registry):
            xyz = registry[k - 1]
            u, v, _ = calib.project(xyz)
            u, v = u * calib.display_scale, v * calib.display_scale
            tops[(round(u), round(v))] = xyz[2]
            return f"{round(u)} {round(v)}"
        if not match:
            raise ValueError(f"no object #{k}")
        side = (m.group(2) or "center").lower()
        u, v = match[0][side]
        tops[(round(u), round(v))] = match[0]["top"]
        return f"{round(u)} {round(v)}"

    return head + re.sub(r"#(\d+)(?:\s+(left|right|center))?", rep, line, flags=re.I), tops


# ------------------------------------------------------------------------------------------------------------------
# observation
# ------------------------------------------------------------------------------------------------------------------
def draw_marker(img: Image.Image, uv: tuple[float, float], grid: bool) -> Image.Image:
    img = img.copy()
    d = ImageDraw.Draw(img)
    if grid:
        for k in range(64, FRAME, 64):
            d.line([(k, 0), (k, FRAME)], fill=(255, 255, 255), width=1)
            d.line([(0, k), (FRAME, k)], fill=(255, 255, 255), width=1)
            d.text((k + 2, 2), str(k), fill=(255, 255, 0))
            d.text((2, k + 2), str(k), fill=(255, 255, 0))
    u, v = uv
    if 0 <= u < FRAME and 0 <= v < FRAME:
        r = 6
        d.ellipse([u - r, v - r, u + r, v + r], outline=(255, 0, 0), width=3)
        d.line([(u - 10, v), (u + 10, v)], fill=(255, 0, 0), width=1)
        d.line([(u, v - 10), (u, v + 10)], fill=(255, 0, 0), width=1)
    return img


def draw_drop(img: Image.Image, pts: list, end_label: bool = True) -> Image.Image:
    """Red line from the tool point straight down to the table, with a ring where it meets the table."""
    img = img.copy()
    d = ImageDraw.Draw(img)
    pts = [(float(u), float(v)) for u, v in pts]
    if len(pts) >= 2:
        d.line(pts, fill=(255, 0, 0), width=2)
    if pts:
        u, v = pts[-1]
        d.ellipse([u - 5, v - 5, u + 5, v + 5], outline=(255, 0, 0), width=2)
        u, v = pts[0]
        d.ellipse([u - 3, v - 3, u + 3, v + 3], fill=(255, 0, 0))
    return img


def grip_state(state: dict[str, Any]) -> str:
    w = state["gripper"]["width"]
    return "open" if w > 7.0 else ("closed" if w < 0.3 else "partly closed")


# ------------------------------------------------------------------------------------------------------------------
# actions: every format becomes PEAR's delta action {"arm": {x,y,z,roll,pitch,yaw}, "gripper": {width}}
# ------------------------------------------------------------------------------------------------------------------
NUM = r"[-+]?\d+(?:\.\d+)?"
JSON_RE = JsonBlockProtocol.JSON_BLOCK_PATTERN


def grip_change(word: str) -> float:
    w = word.strip().lower()
    if w in ("open", "o", "+", "1", "release"):
        return 1.0
    if w in ("close", "c", "grasp", "grip", "-1"):
        return -1.0
    if w in ("keep", "-", "k", "hold", "0", "none", "same"):
        return 0.0
    raise ValueError(f"gripper must be open, close or keep, got {word!r}")


def delta_action(dx=0.0, dy=0.0, dz=0.0, dyaw=0.0, grip=0.0) -> dict[str, Any]:
    return {
        "arm": {"x": float(dx), "y": float(dy), "z": float(dz), "roll": 0.0, "pitch": 0.0, "yaw": float(dyaw)},
        "gripper": {"width": float(grip)},
    }


def clamp_move(a: dict[str, Any], max_cm: float) -> dict[str, Any]:
    for k in ("x", "y", "z"):
        a["arm"][k] = max(-max_cm, min(max_cm, a["arm"][k]))
    return a


VIEW_SIZES = (256, 512, 1024)


def parse_view(view) -> dict:
    """{"agentview": 1024, "wrist": 256, "crop": {"camera": "agentview", "box": [x0, y0, x1, y1]}} (box in 0..1)."""
    out: dict = {}
    if not isinstance(view, dict):
        return out
    for cam in ("agentview", "wrist"):
        if isinstance(view.get(cam), (int, float)):
            out[cam] = min(VIEW_SIZES, key=lambda s: abs(s - float(view[cam])))
    c = view.get("crop")
    if isinstance(c, dict) and isinstance(c.get("box"), (list, tuple)) and len(c["box"]) == 4:
        try:
            x0, y0, x1, y1 = (min(max(float(v), 0.0), 1.0) for v in c["box"])
            if x1 > x0 and y1 > y0:
                cam = c.get("camera", "agentview")
                out["crop"] = (cam if cam in ("agentview", "wrist") else "agentview", (x0, y0, x1, y1))
        except (TypeError, ValueError):
            pass
    return out


def parse_actions(fmt: str, answer: str, state: dict[str, Any], calib: Calib | None, max_chunk: int,
                  depth: np.ndarray | None = None, skill_version: int = 1, objs=None,
                  registry=None) -> list[dict[str, Any]]:
    """Returns the list of PEAR delta actions an answer asks for (one, or several for chunked formats)."""
    arm = state["arm"]
    if fmt == "delta_json":
        blocks = JSON_RE.findall(answer)
        if not blocks:
            raise ValueError("no ```json block")
        action = json.loads(blocks[-1])
        view = action.pop("view", None) if isinstance(action, dict) else None
        JsonBlockProtocol.check_action(action, MotionController.SCHEMA)
        if view is not None:
            action["_view"] = view
        return [action]
    if fmt == "abs_json":
        blocks = JSON_RE.findall(answer)
        if not blocks:
            raise ValueError("no ```json block")
        a = json.loads(blocks[-1])
        for k in ("x", "y", "z", "gripper"):
            if k not in a:
                raise ValueError(f"missing {k!r}")
        yaw = a.get("yaw", arm["yaw"])
        return [delta_action(float(a["x"]) - arm["x"], float(a["y"]) - arm["y"], float(a["z"]) - arm["z"],
                             float(yaw) - arm["yaw"], grip_change(str(a["gripper"])))]
    if fmt in ("compact", "chunk"):
        pat = re.compile(rf"MOVE\s+({NUM})\s+({NUM})\s+({NUM})(?:\s+({NUM}))?\s+(open|close|keep)", re.I)
        found = pat.findall(answer)
        if not found:
            raise ValueError("no line 'MOVE dx dy dz [dyaw] open|close|keep'")
        if fmt == "compact":
            found = found[-1:]
        else:
            # the last block of consecutive MOVE lines is the plan
            found = found[-max_chunk:]
        out = []
        for dx, dy, dz, dyaw, g in found:
            out.append(delta_action(float(dx), float(dy), float(dz), float(dyaw or 0.0), grip_change(g)))
        return out
    if fmt == "point":
        if calib is None:
            raise ValueError("no calibration")
        m = re.findall(rf"POINT\s+({NUM})\s+({NUM})\s+({NUM})\s+(open|close|keep)", answer, re.I)
        if not m:
            raise ValueError("no line 'POINT u v z open|close|keep'")
        u, v, z, g = m[-1]
        target = calib.unproject(float(u), float(v), float(z))
        return [delta_action(target[0] - arm["x"], target[1] - arm["y"], float(z) - arm["z"], 0.0, grip_change(g))]
    if fmt in ("point_depth", "point_depth_or_move"):
        m = re.findall(rf"POINT\s+({NUM})\s+({NUM})\s+({NUM})\s+(open|close|keep)", answer, re.I)
        if not m:
            if fmt == "point_depth_or_move":
                return parse_actions("compact", answer, state, calib, max_chunk)
            raise ValueError("no line 'POINT u v h open|close|keep'")
        if calib is None or depth is None:
            raise ValueError("no depth available")
        u, v, hh, g = m[-1]
        surf = calib.point_3d(float(u), float(v), depth)
        z = surf[2] + float(hh)
        a = delta_action(surf[0] - arm["x"], surf[1] - arm["y"], z - arm["z"], 0.0, grip_change(g))
        a["_surface"] = [round(float(c), 1) for c in surf]
        return [a]
    if fmt == "skills":
        return parse_skill(answer, state, calib, depth, skill_version, objs, registry)
    if fmt in ("skills_ray", "skills_abs"):  # the same skills, targets without the depth map
        return parse_skill(answer, state, calib, depth, skill_version, objs, registry, target=fmt[7:])
    if fmt == "point_or_move":  # pixel target for big moves, MOVE for fine ones
        try:
            return parse_actions("point", answer, state, calib, max_chunk)
        except ValueError:
            return parse_actions("compact", answer, state, calib, max_chunk)
    raise ValueError(f"unknown action format {fmt}")


def abs_action(x=None, y=None, z=None, grip=0.0, nostop=True, via=False) -> dict[str, Any]:
    """An action whose arm target is absolute (base frame, cm), resolved against the state right before it runs.
    via: a waypoint that ends within 1.5 cm at speed instead of at rest (HarnessLiberoEnv's ViaController)."""
    a = delta_action(0, 0, 0, 0, grip)
    a["_abs"] = {"x": x, "y": y, "z": z}
    a["_nostop"] = nostop
    if via:
        a["via"] = True
    return a


def parse_skill(answer: str, state, calib, depth, version: int = 1, objs=None, registry=None,
                target: str = "depth") -> list[dict[str, Any]]:
    """PICK u v d | PLACE u v h | POINT u v h GRIP | MOVE dx dy dz dyaw GRIP, the last one in the answer."""
    tops = {}
    if objs is not None:
        answer, tops = substitute_refs(answer, objs, registry, calib)
    answer = re.sub(r"[(),:=]", " ", answer)  # tolerate PICK (300, 420), 2 and the like
    answer = re.sub(r"\b[uvdh]\d?\b", " ", answer)  # and copied placeholders: MARK u1 255 v1 570
    zm = list(re.finditer(rf"ZOOM\s+({NUM})\s+({NUM})", answer, re.I))
    if zm and not re.search(r"(PICK|PLACE|POINT|MOVE|MARK|GRASP)\s+[-+\d]", answer[zm[-1].end():], re.I):
        return [{"_zoom": (float(zm[-1].group(1)), float(zm[-1].group(2)))}]
    mk = list(re.finditer(rf"MARK((?:\s+{NUM}\s+{NUM}){{1,4}})", answer, re.I))
    others = re.search(r"(PICK|PLACE|POINT|MOVE)\s+[-+\d]", answer[mk[-1].end():], re.I) if mk else None
    if mk and not others:
        nums = [float(x) for x in re.findall(NUM, mk[-1].group(1))]
        return [{"_mark": [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]}]
    pats = {
        "PICK": re.compile(rf"PICK\s+({NUM})\s+({NUM})(?:\s+({NUM}))?", re.I),
        "GRASP": re.compile(rf"GRASP\s+({NUM})\s+({NUM})(?:\s+({NUM}))?", re.I),
        "PLACE": re.compile(rf"PLACE\s+({NUM})\s+({NUM})(?:\s+({NUM}))?", re.I),
        "POINT": re.compile(rf"POINT\s+({NUM})\s+({NUM})\s+({NUM})\s+(open|close|keep)", re.I),
        "MOVE": re.compile(rf"MOVE\s+({NUM})\s+({NUM})\s+({NUM})(?:\s+({NUM}))?\s+(open|close|keep)", re.I),
    }
    best = None
    for name, pat in pats.items():
        for m in pat.finditer(answer):
            if best is None or m.start() > best[1].start():
                best = (name, m)
    if best is None:
        raise ValueError("no line 'PICK u v [d]', 'PLACE u v [h]', 'POINT u v h GRIP' or 'MOVE dx dy dz dyaw GRIP'")
    name, m = best
    if name == "MOVE":
        dx, dy, dz, dyaw, g = m.groups()
        return [delta_action(float(dx), float(dy), float(dz), float(dyaw or 0.0), grip_change(g))]
    g3 = m.group(3)
    if target == "depth":
        if calib is None or depth is None:
            raise ValueError("no depth available")
        u, v = float(m.group(1)), float(m.group(2))
        surf = calib.point_3d(u, v, depth)
        sx, sy, sz = (float(c) for c in surf)
        if (round(u), round(v)) in tops:  # an object reference: use the object's top, not the depth at one pixel
            sz = max(sz, tops[(round(u), round(v))])
    else:  # ray: agentview pixel seen at height z; abs: base-frame x y z. z is the fingertip target itself
        if g3 is None:
            raise ValueError(f"{name} needs three numbers")
        sz, g3 = float(g3), "0"
        if target == "ray":
            if calib is None:
                raise ValueError("no calibration")
            sx, sy, _ = (float(c) for c in calib.unproject(float(m.group(1)), float(m.group(2)), sz))
        else:
            sx, sy = float(m.group(1)), float(m.group(2))
    z_now = state["arm"]["z"]
    if name == "POINT":
        a = abs_action(sx, sy, sz + float(g3), grip_change(m.group(4)), nostop=False)
        seq = [a]
    elif name == "GRASP":  # PICK without the lift: for handles and knobs, then MOVE to pull or turn
        d = float(g3) if g3 else 1.0
        seq = []
        if z_now < sz + 6.0:
            seq.append(abs_action(None, None, sz + 8.0, 1.0, via=True))
        seq += [abs_action(sx, sy, max(sz + 6.0, min(z_now, sz + 12.0)), 1.0, via=True),
                abs_action(sx, sy, sz - d, 0.0),
                abs_action(None, None, None, -1.0)]
    elif name == "PICK" and version >= 3:
        d = float(g3) if g3 else 3.0
        seq = []
        if z_now < sz + 6.0:
            seq.append(abs_action(None, None, sz + 8.0, 1.0, via=True))
        seq += [abs_action(sx, sy, max(sz + 6.0, min(z_now, sz + 12.0)), 1.0, via=True),
                abs_action(sx, sy, sz - d, 0.0),
                abs_action(None, None, None, -1.0),
                abs_action(None, None, sz + 10.0, 0.0, via=True)]
        if version >= 4 and calib is not None:  # remember how far the object will hang below the fingertips
            support = calib.table_z_cm if calib.table_z_cm is not None else sz - 2.0 * d
            calib.pick_hang = float(min(15.0, max(0.0, (sz - d) - support)))
    elif name == "PLACE" and version >= 4:
        # h is the gap under the held object's bottom; add how far it hangs below the fingertips (from the PICK)
        hh = float(g3) if g3 else 1.0
        hang = getattr(calib, "pick_hang", 3.0) if calib is not None else 3.0
        hh = min(max(hh, 0.0), 6.0) + hang
        carry = max(z_now, sz + hh + 8.0)
        seq = [abs_action(sx, sy, carry, 0.0, via=True),
               abs_action(sx, sy, sz + hh, 0.0),
               abs_action(None, None, None, 1.0),
               abs_action(None, None, sz + hh + 8.0, 0.0, via=True)]
    elif name == "PLACE" and version >= 3:
        hh = float(g3) if g3 else 4.0
        carry = max(z_now, sz + hh + 8.0)
        seq = [abs_action(sx, sy, carry, 0.0, via=True),
               abs_action(sx, sy, sz + hh, 0.0),
               abs_action(None, None, None, 1.0),
               abs_action(None, None, sz + hh + 8.0, 0.0, via=True)]
    elif name == "PICK" and version >= 2:
        # fewer, merged moves (each move ends at rest and costs motor steps): lift only when low, travel open
        d = float(g3) if g3 else 3.0
        seq = []
        if z_now < sz + 6.0:
            seq.append(abs_action(None, None, sz + 8.0, 1.0))
        seq += [abs_action(sx, sy, max(sz + 6.0, min(z_now, sz + 12.0)), 1.0),
                abs_action(sx, sy, sz - d, 0.0),
                abs_action(None, None, None, -1.0),
                abs_action(None, None, sz + 10.0, 0.0)]
    elif name == "PLACE" and version >= 2:
        hh = float(g3) if g3 else 4.0
        carry = max(z_now, sz + hh + 8.0)
        seq = [abs_action(sx, sy, carry, 0.0),
               abs_action(sx, sy, sz + hh, 0.0),
               abs_action(None, None, None, 1.0),
               abs_action(None, None, sz + hh + 8.0, 0.0)]
    elif name == "PICK":
        d = float(g3) if g3 else 3.0
        hover = max(z_now, sz + 10.0)
        seq = [abs_action(None, None, max(z_now, sz + 10.0), 1.0),   # up if needed, open
               abs_action(sx, sy, hover, 0.0),                         # over the object
               abs_action(sx, sy, sz - d, 0.0),                        # fingertips d cm below the pointed top
               abs_action(None, None, None, -1.0),                     # close
               abs_action(None, None, sz + 15.0, 0.0)]                 # lift
    else:  # PLACE
        hh = float(g3) if g3 else 4.0
        carry = max(z_now, sz + 15.0)
        seq = [abs_action(None, None, carry, 0.0),
               abs_action(sx, sy, carry, 0.0),
               abs_action(sx, sy, sz + hh, 0.0),
               abs_action(None, None, None, 1.0),                      # open
               abs_action(None, None, sz + hh + 10.0, 0.0)]
    if target == "depth":
        seq[0]["_surface"] = [round(sx, 1), round(sy, 1), round(sz, 1)]
    seq[0]["_skill"] = name
    return seq


# ------------------------------------------------------------------------------------------------------------------
# model
# ------------------------------------------------------------------------------------------------------------------
NOTES_HEAD = ("Notes you wrote yourself earlier, while exploring this same scene with no task (from a different start, "
              "so objects may sit a few cm away from where the notes say):\n")


class ContextFull(RuntimeError):
    pass


class Model:
    def __init__(self) -> None:
        import tinker
        from tinker_cookbook import renderers, tokenizer_utils

        self.tinker = tinker
        self.tok = tokenizer_utils.get_tokenizer(TOKENIZER_MODEL)
        self.renderer = renderers.get_renderer("tml_v0", self.tok)
        # one Tinker session per container: the server caps active sessions per account
        for attempt in range(12):
            try:
                self.service = tinker.ServiceClient()
                self.client = self.service.create_sampling_client(base_model=MODEL)
                if hasattr(self.client, "result"):
                    self.client = self.client.result()
                break
            except Exception as exc:
                print(f"[model] session create failed ({type(exc).__name__}: {str(exc)[:160]}); retrying", flush=True)
                time.sleep(min(120, 5 * 2 ** attempt))
        else:
            raise RuntimeError("could not create a Tinker session")

    def close(self) -> None:
        try:
            fut = self.service.close("success")
            if hasattr(fut, "result"):
                fut.result()
        except Exception as exc:
            print(f"[model] session close failed: {type(exc).__name__}: {str(exc)[:160]}", flush=True)

    def count(self, text: str) -> int:
        try:
            return len(self.tok.encode(text))
        except Exception:
            return len(text) // 4

    def sample(self, messages, effort: float, max_tokens: int, temperature: float, log, force_answer: bool = False,
               force_tokens: int = 300, fmt: str = "") -> dict[str, Any]:
        prompt = self.renderer.build_generation_prompt(messages, effort=effort)
        room = CONTEXT_LIMIT - prompt.length - 64
        if room < 1024:
            raise ContextFull(f"context full: prompt {prompt.length} tokens")
        max_tokens = min(max_tokens, room)
        params = self.tinker.SamplingParams(
            max_tokens=max_tokens, temperature=temperature, stop=self.renderer.get_stop_sequences()
        )
        errors = []
        for attempt in range(10):
            t = time.time()
            try:
                res = self.client.sample(prompt, 1, params).result()
                seq = res.sequences[0]
                tokens = list(seq.tokens)
                forced = False
                cache_hit = int(res.prompt_cache_hit_tokens or 0)
                if force_answer and str(seq.stop_reason).endswith("length"):
                    # budget forcing: close the cut-off thinking and let the model write its answer
                    if tokens and tokens[-1] in (END_MESSAGE,):
                        tokens = tokens[:-1]
                    tail = tokens + [END_MESSAGE, MESSAGE_MODEL, CONTENT_TEXT]
                    hint = self.tok.encode(FORCE_PREFILL.get(fmt, FORCE_DEFAULT))
                    p2 = self.tinker.ModelInput(chunks=[*prompt.chunks, self.tinker.types.EncodedTextChunk(tokens=tail + hint)])
                    res2 = self.client.sample(p2, 1, self.tinker.SamplingParams(
                        max_tokens=force_tokens, temperature=temperature, stop=self.renderer.get_stop_sequences())).result()
                    tokens = tail + hint + list(res2.sequences[0].tokens)
                    forced = True
                lat = time.time() - t
                msg, term = self.renderer.parse_response(tokens)
                content = msg["content"]
                thinking, text = "", ""
                if isinstance(content, str):
                    text = content
                else:
                    for part in content:
                        if part.get("type") == "thinking":
                            thinking += part.get("thinking", "")
                        elif part.get("type") == "text":
                            text += part.get("text", "")
                return {
                    "thinking": thinking, "text": text, "termination": str(term), "stop_reason": str(seq.stop_reason),
                    "prompt_tokens": prompt.length, "cache_hit": cache_hit, "forced": forced,
                    "gen_tokens": len(tokens), "latency": lat, "attempts": attempt + 1, "errors": errors,
                }
            except Exception as exc:
                err = f"{type(exc).__name__}: {str(exc)[:200]}"
                errors.append({"t": round(time.time() - t, 1), "err": err})
                log(f"sample error (attempt {attempt + 1}): {err}")
                time.sleep(min(60, 2 ** attempt))
        raise RuntimeError(f"sampling failed 10 times: {errors[-1]}")


class FakeModel:
    """Scripted: goes down 10 cm, closes, up 10 cm. Exercises sim, formats, logs, overlays."""

    def __init__(self) -> None:
        self.n = 0

    def count(self, text: str) -> int:
        return len(text.split())

    def sample(self, messages, effort, max_tokens, temperature, log, force_answer=False, force_tokens=300, fmt=""):
        self.n += 1
        plan = ["PICK #1 left 2", "ZOOM 294 500", "GRASP 294 500 1", "MARK 294 500 220 720", "PICK 294 500 2", "PLACE 110 360 4", "POINT 130 250 10 open", "MOVE 0 0 -10 0 keep", "MOVE 5 0 0 0 keep", "MOVE 0 5 0 0 keep", "MOVE 0 0 -5 0 close",
                "MOVE 0 0 15 0 keep", "MOVE -10 -10 0 0 open"]
        text = plan[(self.n - 1) % len(plan)]
        return {"thinking": "fake", "text": text, "termination": "fake", "stop_reason": "stop", "prompt_tokens": 0,
                "cache_hit": 0, "gen_tokens": 3, "latency": 0.0, "attempts": 1, "errors": []}


# ------------------------------------------------------------------------------------------------------------------
# episode
# ------------------------------------------------------------------------------------------------------------------
def run_episode(cfg: dict[str, Any], env_args: dict[str, Any], out: Path, fake: bool = False, model=None) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "log.txt", "a")

    def log(msg: str) -> None:
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    t_start = time.time()
    model = model or (FakeModel() if fake else Model())
    sim = Sim(env_args, out / "sim_log")
    first = sim.call(None)
    task_instruction = first["instruction"]
    # self-pretraining exploration: the real task is hidden and replaced by an exploration brief
    instruction = cfg.get("instruction_override") or task_instruction
    notes = cfg.get("notes_text", "")
    if cfg.get("notes_file"):
        key = f"{env_args['suite']}:{env_args['task_id']}"
        nf = Path(cfg["notes_file"])
        notes = json.loads((nf if nf.is_absolute() else Path(__file__).parent / nf).read_text()).get(key, "")
    if cfg.get("dump_first"):
        pickle.dump({k: v for k, v in first.items() if k != "images"}, open(out / "first.pkl", "wb"))
    calib = Calib(first["extras"]) if first.get("extras") and "K" in first["extras"] else None
    if calib is not None and cfg.get("agent_size"):
        calib.display_scale = cfg["agent_size"] / FRAME
    if calib is not None and calib.table_z_cm is None and cfg.get("table_from_depth") and (first.get("extras") or {}).get("depth") is not None:
        calib.table_z_cm = estimate_table_z(first["extras"]["depth"], calib)
        log(f"table height from depth: {calib.table_z_cm}")
    system = prompts.system_prompt(cfg, instruction, calib, first)
    (out / "system_prompt.md").write_text(system)
    log(f"{env_args} {instruction!r} variant={cfg['name']}")
    if calib is None:
        log(f"no calibration; extras={str(first.get('extras'))[:500]} keys={list(first)}")
    else:
        log(f"table_z_cm={calib.table_z_cm} eef_px={calib.project([first['state']['arm'][k] for k in 'xyz'])}")

    fmt = cfg["action_format"]
    history_mode = cfg.get("history", "full")
    keep_thinking = cfg.get("keep_thinking", True)
    max_rounds = cfg.get("max_rounds", 40)
    save_frames = cfg.get("save_frames", True)

    view_req: dict[str, int] = {}

    def obs_content(result, note: str, marks=None) -> list[dict[str, Any]]:
        state = result["state"]
        ex = result.get("extras") or {}
        imgs = list(result["images"])
        if cfg.get("proposals") and calib is not None and ex.get("depth") is not None:
            if "_objs" not in result:
                try:
                    objs = propose_objects(ex["depth"], calib, state, robot_mask=ex.get("robot_mask"))
                    result["_objs"] = assign_ids(objs, registry) if cfg.get("stable_ids") else objs
                except Exception as exc:
                    result["_objs"] = []
                    log(f"proposals failed: {exc!r}")
            note = (proposals_text(result["_objs"]) + ("\n" + note if note else ""))
        if cfg.get("oracle_objects") and ex.get("objects_world") and (cfg["oracle_objects"] is True or result is first):
            import loc_prompt
            pos = loc_prompt.base_frame(ex)
            if cfg.get("oracle_noise"):
                pos = {k: (np.array(v) + np.random.normal(0, cfg["oracle_noise"], 3)).round(1).tolist() for k, v in pos.items()}
            head = "Object positions (each object's origin, same frame as the tool point, cm): "
            if cfg["oracle_objects"] == "first":
                head = "Object positions at the start (each object's origin, same frame as the tool point, cm): "
            if cfg["oracle_objects"] == "self":
                head = "Object positions at the start (your own estimate from the images; each object's origin, same frame as the tool point, cm): "
                try:
                    pos = loc_prompt.estimate(model.tinker, model.renderer, model.tok, getattr(model, "loc_client", model.client), state, result["images"][0], result["images"][1],
                                              list(pos), cfg.get("loc_temperature", 1.0))
                    log(f"self-localized {pos} truth {loc_prompt.base_frame(ex)}")
                except Exception as exc:
                    pos = {}
                    log(f"self-localize failed: {exc!r}")
            size = {}
            if cfg.get("oracle_extent") and ex.get("objects_extent"):
                size = {loc_prompt.display(k): f", size {hi[0] - lo[0]:.1f} x {hi[1] - lo[1]:.1f} x {hi[2] - lo[2]:.1f} cm along x, y, z, "
                        f"spanning x {lo[0]} to {hi[0]}, y {lo[1]} to {hi[1]}, z {lo[2]} to {hi[2]}" for k, (lo, hi) in ex["objects_extent"].items()}
            if cfg["oracle_objects"] == "names":
                note = "Objects in the scene: " + ", ".join(pos) + ("\n" + note if note else "")
                pos = {}
            if pos:
                note = head + "; ".join(f"{k}: x={p[0]} y={p[1]} z={p[2]}" + size.get(k, "") for k, p in pos.items()) + ("\n" + note if note else "")
        if notes and result is first:
            note = (NOTES_HEAD + notes.strip() + "\n[end of notes]") + ("\n" + note if note else "")
        text, uv = prompts.observation_text(cfg, state, ex, calib, result.get("outcome"), note)
        if cfg.get("drop_line") and calib is not None:
            ex_w2p = (result.get("extras") or {}).get("wrist_world_to_pixel")
            lines = calib.drop_lines([state["arm"][k] for k in ("x", "y", "z")], ex_w2p)
            imgs[0] = draw_drop(imgs[0], lines["agentview"])
            if cfg.get("grid"):
                imgs[0] = draw_marker(imgs[0], (-100, -100), True)
            if "wrist" in lines and cfg.get("wrist_line", True):
                imgs[1] = draw_drop(imgs[1], lines["wrist"])
        elif cfg.get("marker") and calib is not None and uv is not None:
            imgs[0] = draw_marker(imgs[0], uv, cfg.get("grid", False))
        elif cfg.get("grid"):
            imgs[0] = draw_marker(imgs[0], (-100, -100), True)
        size = cfg.get("img_size", FRAME)
        if size != FRAME:
            imgs = [im.resize((size, size), Image.BILINEAR) for im in imgs]
        if cfg.get("agent_size") and imgs[0].size[0] != cfg["agent_size"]:
            imgs[0] = imgs[0].resize((cfg["agent_size"], cfg["agent_size"]), Image.BICUBIC)
        if cfg.get("dynamic_res"):  # the model picks each camera's resolution for the next observation
            for i, cam in enumerate(LiberoEnv.CAMERAS[:len(imgs)]):
                px = view_req.get(cam, 512)
                if imgs[i].size[0] != px:
                    imgs[i] = imgs[i].resize((px, px), Image.BICUBIC if px > imgs[i].size[0] else Image.BILINEAR)
        if cfg.get("wrist_size") and len(imgs) > 1:
            imgs[1] = imgs[1].resize((cfg["wrist_size"], cfg["wrist_size"]), Image.BILINEAR)
        if cfg.get("proposals") and result.get("_objs"):
            imgs[0] = draw_proposals(imgs[0], result["_objs"])
        if marks:
            imgs[0] = imgs[0].copy()
            d = ImageDraw.Draw(imgs[0])
            for i, (mu, mv) in enumerate(marks):
                d.ellipse([mu - 7, mv - 7, mu + 7, mv + 7], outline=(0, 255, 255), width=3)
                d.text((mu + 9, mv - 9), str(i + 1), fill=(0, 255, 255))
        content: list[dict[str, Any]] = [{"type": "text", "text": text}]
        for cam, im in zip(LiberoEnv.CAMERAS, imgs):
            if cam not in cfg.get("cameras", ["agentview", "wrist"]):
                continue
            content.append({"type": "text", "text": f"[{cam}]"})
            content.append({"type": "image", "image": im})
        crop = view_req.pop("crop", None)
        if cfg.get("dynamic_res") and crop:  # a patch the model asked to look at again, cut from the 512 px frame
            cam, (x0, y0, x1, y1) = crop
            src = result["images"][LiberoEnv.CAMERAS.index(cam)]
            W, H = src.size
            box = (int(x0 * W), int(y0 * H), max(int(x1 * W), int(x0 * W) + 8), max(int(y1 * H), int(y0 * H) + 8))
            patch = src.crop(box)
            scale = min(1024 / patch.size[0], 1024 / patch.size[1], 8.0)
            patch = patch.resize((max(8, int(patch.size[0] * scale)), max(8, int(patch.size[1] * scale))), Image.BICUBIC)
            content.append({"type": "text", "text": f"[{cam} crop x {x0:.2f}-{x1:.2f}, y {y0:.2f}-{y1:.2f} of the image]"})
            content.append({"type": "image", "image": patch})
        return content, imgs

    base_msgs = [{"role": "system", "content": system}]
    turns: list[dict[str, Any]] = []  # full mode: alternating user/assistant
    registry: list = []  # object positions behind the stable #ids
    action_log: list[str] = []
    content, imgs = obs_content(first, "")
    if save_frames:
        imgs[0].save(out / "r00_agentview.png")
        if len(imgs) > 1:
            imgs[1].save(out / "r00_wrist.png")
    turns.append({"role": "user", "content": content})
    last = first
    stats = {"rounds": 0, "gen_tokens": 0, "think_tokens": 0, "prompt_tokens": 0, "cache_hit": 0, "sample_s": 0.0,
             "sim_s": 0.0, "api_errors": 0, "parse_errors": 0, "actions": 0, "forced": 0, "recovered": 0}
    success, end_reason = False, "max_rounds"
    consecutive_bad = 0

    while stats["rounds"] < max_rounds:
        stats["rounds"] += 1
        rnd = stats["rounds"]
        if history_mode == "full":
            window = turns[-(2 * cfg["window"] + 1):] if cfg.get("window") else turns
            messages = base_msgs + window
        else:  # stateless: system + a log of past actions + the current observation
            cur = turns[-1]
            log_text = prompts.action_log_text(action_log, cfg)
            messages = base_msgs + [{"role": "user", "content": [{"type": "text", "text": log_text}] + cur["content"]}]
        try:
            s = model.sample(messages, cfg.get("effort", 0.9), cfg.get("max_tokens", 8192), cfg.get("temperature", 1.0), log,
                             force_answer=cfg.get("force_answer", False), fmt=fmt)
        except ContextFull:
            end_reason = "context"
            break
        except Exception as exc:
            end_reason = f"api: {exc}"[:300]
            break
        stats["gen_tokens"] += s["gen_tokens"]
        think_n = model.count(s["thinking"]) if s["thinking"] else 0
        stats["think_tokens"] += think_n
        stats["prompt_tokens"] += s["prompt_tokens"]
        stats["cache_hit"] += s["cache_hit"]
        stats["sample_s"] += s["latency"]
        stats["api_errors"] += len(s["errors"])
        stats["forced"] += int(bool(s.get("forced")))
        record = {"round": rnd, **{k: s[k] for k in ("prompt_tokens", "cache_hit", "gen_tokens", "latency", "attempts",
                                                       "termination", "stop_reason", "errors")},
                  "forced": s.get("forced", False),
                  "think_tokens": think_n, "thinking": s["thinking"], "text": s["text"]}

        # the assistant turn as it enters history
        a_content: list[dict[str, Any]] = []
        if keep_thinking and s["thinking"]:
            a_content.append({"type": "thinking", "thinking": s["thinking"]})
        a_content.append({"type": "text", "text": s["text"] or "(no answer)"})

        try:
            actions = parse_actions(fmt, s["text"], last["state"], calib, cfg.get("max_chunk", 4),
                                    (last.get("extras") or {}).get("depth"), cfg.get("skill_version", 1),
                                    last.get("_objs"), registry)
            if cfg.get("max_move_cm"):
                actions = [clamp_move(a, cfg["max_move_cm"]) for a in actions]
            err = None
        except (ValueError, InvalidAction, json.JSONDecodeError, KeyError, TypeError) as exc:
            actions, err = [], str(exc)[:200]
            if cfg.get("recover_from_thinking", True) and s["thinking"]:
                # the model often settles the action at the end of its thinking and then leaves it out of the answer
                try:
                    actions = parse_actions(fmt, s["thinking"][-800:], last["state"], calib, cfg.get("max_chunk", 4),
                                            (last.get("extras") or {}).get("depth"), cfg.get("skill_version", 1),
                                    last.get("_objs"), registry)
                    if cfg.get("max_move_cm"):
                        actions = [clamp_move(a, cfg["max_move_cm"]) for a in actions]
                    record["recovered"] = True
                    stats["recovered"] += 1
                    err = None
                except (ValueError, InvalidAction, json.JSONDecodeError, KeyError, TypeError):
                    pass
        record["parse_error"] = err

        if err:
            stats["parse_errors"] += 1
            consecutive_bad += 1
            log(f"r{rnd}: parse error: {err} (gen {s['gen_tokens']}, {s['termination']})")
            if consecutive_bad >= cfg.get("max_bad", 3):
                end_reason = f"parse: {err}"
                with open(out / "rounds.jsonl", "a") as f:
                    f.write(json.dumps(record) + "\n")
                break
            if history_mode == "full":
                turns.append({"role": "assistant", "content": a_content})
                turns.append({"role": "user", "content": [{"type": "text", "text": prompts.parse_fix_text(cfg, err)}]})
            else:
                action_log.append(f"(your last reply had no valid action: {err}; nothing moved)")
            with open(out / "rounds.jsonl", "a") as f:
                f.write(json.dumps(record) + "\n")
            continue
        consecutive_bad = 0

        if actions and "_zoom" in actions[0]:
            zu, zv = actions[0]["_zoom"]
            sc = calib.display_scale if calib is not None else 1.0
            cu, cv = zu / sc, zv / sc  # in 512 px frame coordinates
            half = 64
            x0 = int(min(max(cu - half, 0), FRAME - 2 * half))
            y0 = int(min(max(cv - half, 0), FRAME - 2 * half))
            crop = last["images"][0].crop((x0, y0, x0 + 2 * half, y0 + 2 * half)).resize((512, 512), Image.BICUBIC)
            dz = ImageDraw.Draw(crop)
            for k in range(0, 2 * half + 1, 16):  # ticks in the agentview pixel units the model uses
                px = k * 4
                dz.line([(px, 0), (px, 6)], fill=(255, 255, 0), width=1)
                dz.line([(0, px), (6, px)], fill=(255, 255, 0), width=1)
                if k % 32 == 0:
                    dz.text((px + 2, 8), str(int((x0 + k) * sc)), fill=(255, 255, 0))
                    dz.text((8, px + 2), str(int((y0 + k) * sc)), fill=(255, 255, 0))
            note = (f"Zoom only, the robot did not move. The extra image is agentview pixels u {x0 * sc:.0f}-{(x0 + 2 * half) * sc:.0f}, "
                    f"v {y0 * sc:.0f}-{(y0 + 2 * half) * sc:.0f} magnified {4 / sc:.0f}x; the yellow labels are agentview pixel "
                    f"coordinates, so you can read exact pixels off it.")
            record.update(zoom=[zu, zv])
            with open(out / "rounds.jsonl", "a") as f:
                f.write(json.dumps(record) + "\n")
            log(f"r{rnd}: ZOOM {zu},{zv} gen {s['gen_tokens']}")
            action_log.append(f"zoomed at ({zu:.0f}, {zv:.0f}) (no motion)")
            content = [{"type": "text", "text": note}, {"type": "text", "text": "[zoom]"}, {"type": "image", "image": crop}]
            if save_frames:
                crop.save(out / f"r{rnd:02d}_zoom.png")
            if history_mode == "full":
                turns.append({"role": "assistant", "content": a_content})
                turns.append({"role": "user", "content": content})
            continue

        if actions and "_mark" in actions[0]:
            marks = actions[0]["_mark"]
            descr = []
            for i, (mu, mv) in enumerate(marks):
                try:
                    pt = calib.point_3d(mu, mv, (last.get("extras") or {}).get("depth"))
                    tz = calib.table_z_cm or 0.0
                    descr.append(f"mark {i + 1} at ({mu:.0f}, {mv:.0f}): surface at x={pt[0]:.1f} y={pt[1]:.1f} "
                                 f"z={pt[2]:.1f} cm ({pt[2] - tz:.1f} cm above the table)")
                except Exception as exc:
                    descr.append(f"mark {i + 1}: {exc}")
            note = "Marks only, the robot did not move. Cyan numbered rings show your marks in agentview. " + "; ".join(descr)
            stats["marks"] = stats.get("marks", 0) + 1
            record.update(marks=marks, mark_note=note)
            with open(out / "rounds.jsonl", "a") as f:
                f.write(json.dumps(record) + "\n")
            log(f"r{rnd}: MARK {marks} gen {s['gen_tokens']}")
            action_log.append(f"marked {marks} (no motion)")
            content, imgs = obs_content(last, note, marks)
            if history_mode == "full":
                turns.append({"role": "assistant", "content": a_content})
                turns.append({"role": "user", "content": content})
            else:
                turns = [{"role": "user", "content": content}]
            continue

        # execute (several actions for chunked formats; stop early on contact or the end)
        t = time.time()
        result = None
        outcomes = []
        surface_note = ""
        steps = []
        cur_state = last["state"]
        for a in actions:
            a.pop("_skill", None)
            if "_view" in a:
                view_req.update(parse_view(a.pop("_view")))
            if "_surface" in a:
                sx, sy, sz = a.pop("_surface")
                tz = calib.table_z_cm if calib is not None and calib.table_z_cm is not None else 0.0
                surface_note = f"The pixel you pointed at is a surface at x={sx} y={sy} z={sz} cm ({sz - tz:.1f} cm above the table)."
            nostop = a.pop("_nostop", False)
            if "_abs" in a:
                tgt = a.pop("_abs")
                for k in ("x", "y", "z"):
                    if tgt[k] is not None:
                        a["arm"][k] = float(tgt[k]) - cur_state["arm"][k]
            result = sim.call(a)
            steps.append(result["executed"])
            cur_state = result["state"] if result["state"] is not None else cur_state
            stats["actions"] += 1
            outcomes.append(result["outcome"])
            if result["done"] or result["images"] is None or (result["outcome"] == "stopped" and not nostop):
                break
        sim_s = time.time() - t
        stats["sim_s"] += sim_s
        record.update(actions=actions, outcomes=outcomes, steps=steps, sim_s=round(sim_s, 2), state_after=result["state"],
                      held=(result.get("extras") or {}).get("held"))
        with open(out / "rounds.jsonl", "a") as f:
            f.write(json.dumps(record) + "\n")
        log(f"r{rnd}: prompt {s['prompt_tokens']} (cached {s['cache_hit']}) gen {s['gen_tokens']} "
            f"({think_n} think) {s['latency']:.1f}s -> {outcomes} steps {steps} state {result['state']['arm']} "
            f"w={result['state']['gripper']['width']} held={record['held']}")
        action_log.append(prompts.describe_action(s["text"], actions, outcomes, cfg))

        if result["done"] or result["images"] is None:
            success = bool(result["done"]) and sum(float(r) for r in result["rewards"]) > 0
            end_reason = "success" if success else "budget"
            break
        note = surface_note
        if cfg.get("loop_notes"):
            prev, now = last["state"], result["state"]
            moved = max(abs(now["arm"][k] - prev["arm"][k]) for k in ("x", "y", "z"))
            grip_moved = abs(now["gripper"]["width"] - prev["gripper"]["width"])
            if moved < 0.5 and grip_moved < 0.5:
                note += " Nothing moved: your last action left the robot where it was."
            recent = action_log[-3:]
            if len(recent) == 3 and len(set(r.split(" -> ")[0] for r in recent)) == 1:
                note += " You sent the same action three times in a row; it is not working, so change the approach."
        last = result
        content, imgs = obs_content(result, note.strip())
        if save_frames:
            imgs[0].save(out / f"r{rnd:02d}_agentview.png")
            if len(imgs) > 1:
                imgs[1].save(out / f"r{rnd:02d}_wrist.png")
        if history_mode == "full":
            turns.append({"role": "assistant", "content": a_content})
            turns.append({"role": "user", "content": content})
            if s["prompt_tokens"] + s["gen_tokens"] + 2000 + cfg.get("max_tokens", 8192) + cfg.get("reserve", 0) > CONTEXT_LIMIT:
                end_reason = "context"
                break
        else:
            turns = [{"role": "user", "content": content}]

    sim.close()
    written = ""
    if cfg.get("write_notes") and history_mode == "full" and not fake:
        # the model writes its own document about the scene, with the whole exploration in context
        msgs = base_msgs + turns + [{"role": "user", "content": [{"type": "text", "text": cfg["write_notes"]}]}]
        if turns[-1]["role"] == "user":  # the last observation stays; the request goes after it
            msgs = base_msgs + turns[:-1] + [{"role": "user", "content": turns[-1]["content"] + [{"type": "text", "text": "\n\n" + cfg["write_notes"]}]}]
        try:
            s = model.sample(msgs, cfg.get("effort", 0.9), cfg.get("notes_tokens", 6144), cfg.get("temperature", 1.0), log)
            written = s["text"].strip() or s["thinking"][-3000:]
            stats["gen_tokens"] += s["gen_tokens"]
            stats["notes_tokens"] = s["gen_tokens"]
            (out / "notes.md").write_text(written)
        except Exception as exc:
            log(f"notes failed: {exc!r}")
    summary = {
        "variant": cfg["name"], "env": env_args, "instruction": task_instruction, "success": success,
        "end_reason": end_reason, "wall_s": round(time.time() - t_start, 1), **stats,
        "native_steps": len(sim.history), "notes_in": len(notes), **({"notes": written} if cfg.get("write_notes") else {}),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    log(f"END {summary}")
    logf.close()
    return summary


if __name__ == "__main__":
    import argparse

    import variants

    p = argparse.ArgumentParser()
    p.add_argument("--variant", default="v1_guided")
    p.add_argument("--episode", default="libero_spatial:0:0")
    p.add_argument("--out", default="/tmp/harness_out")
    p.add_argument("--fake", action="store_true")
    a = p.parse_args()
    suite, task, trial = a.episode.split(":")
    cfg = variants.get(a.variant)
    if a.fake:
        cfg = {**cfg, "action_format": "compact", "max_rounds": 6}
    try:
        run_episode(cfg, {"suite": suite, "task_id": int(task), "trial_id": int(trial)}, Path(a.out), fake=a.fake)
    except Exception:
        traceback.print_exc()
        raise
