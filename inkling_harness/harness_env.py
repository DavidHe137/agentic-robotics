"""LiberoEnv plus extras the harness can show the model: a grasp signal and the agentview camera calibration.

Lives at pear/envs/libero/harness_env.py inside the image, so PEAR's simulator process can import it.
Everything else (replay, MotionController, 180-degree frames, step budgets) is PEAR's LiberoEnv unchanged.
"""

from __future__ import annotations

import os
from typing import Any

import numpy as np

from pear.envs.libero.controller import MotionController
from pear.envs.libero.env import LiberoEnv


class ViaController(MotionController):
    """A waypoint: the move ends as soon as the tool point is within 1.5 cm of its target, at any speed, so the
    next move blends in instead of braking to rest (each rest costs motor steps out of the episode's budget)."""

    POS_TOL_M = 0.015
    ROT_TOL_RAD = 0.08
    REST_MPS = 1e9
    REST_RADPS = 1e9
    GRIP_TOL_CM = 8.0  # do not wait for the fingers either


class HarnessLiberoEnv(LiberoEnv):
    # camera resolution; the harness sets HARNESS_FRAME (inherited by the sim's server process) to render natively larger
    FRAME_SIZE = int(os.environ.get("HARNESS_FRAME", LiberoEnv.FRAME_SIZE))
    # LIBERO-90 is not in PEAR's table; 400 native steps is the budget the common LIBERO eval scripts use for it
    MAX_STEP_N_BY_SUITE = {**LiberoEnv.MAX_STEP_N_BY_SUITE, "libero_90": 400}

    def rollout(self, history, action):
        import pear.envs.libero.env as env_module

        self._extras = None
        via = bool(action and action.get("via"))
        if action is not None:
            action = {k: v for k, v in action.items() if k in ("arm", "gripper")}
        env_module.MotionController = ViaController if via else MotionController
        try:
            result = super().rollout(history, action)
        finally:
            env_module.MotionController = MotionController
        result["extras"] = self._extras
        return result

    def _close_scene(self) -> None:  # runs in rollout's finally, after the frames were rendered
        if self.scene is not None and getattr(self, "_extras", "skip") is None:
            try:
                self._extras = self._compute_extras()
            except Exception as exc:  # never let the extras break an episode
                self._extras = {"error": repr(exc)[:300]}
        super()._close_scene()

    def _compute_extras(self) -> dict[str, Any]:
        scene = self.scene
        env = scene.env
        sim = scene.sim
        extras: dict[str, Any] = {}
        # grasp signal: robosuite's own finger-contact check against every movable object (a stand-in for a
        # force/tactile "something is between the fingers" signal on a real gripper)
        held = []
        gripper = env.robots[0].gripper
        for name, obj in getattr(env, "objects_dict", {}).items():
            try:
                if env._check_grasp(gripper=gripper, object_geoms=obj):
                    held.append(name)
            except Exception:
                pass
        extras["held"] = held
        objects = {}
        for group in ("objects_dict", "fixtures_dict"):
            for name in getattr(env, group, {}):
                try:
                    objects[name] = np.asarray(sim.data.body_xpos[env.obj_body_id[name]], dtype=float).tolist()
                except Exception:
                    pass
        extras["objects_world"] = objects
        try:  # axis-aligned extent of each object in the robot's base frame (cm), from its mesh vertices
            m, bp, br = sim.model, *MotionController._base(scene)
            root = {}
            for name in objects:
                root[int(env.obj_body_id[name])] = name
            ext = {}
            for gid in range(m.ngeom):
                b = int(m.geom_bodyid[gid])
                while b > 0 and b not in root:
                    b = int(m.body_parentid[b])
                if b not in root or int(m.geom_contype[gid]) == 0 and int(m.geom_conaffinity[gid]) == 0 and int(m.geom_group[gid]) == 0:
                    continue
                pos, mat = np.asarray(sim.data.geom_xpos[gid]), np.asarray(sim.data.geom_xmat[gid]).reshape(3, 3)
                mid = int(m.geom_dataid[gid])
                if mid >= 0:
                    v = np.asarray(m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]])
                else:
                    sz = np.asarray(m.geom_size[gid])
                    r = float(m.geom_rbound[gid])
                    half = sz if int(m.geom_type[gid]) == 6 else np.array([r, r, r])
                    v = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * half
                pts = ((v @ mat.T + pos) - bp) @ br * 100
                lo, hi = pts.min(0), pts.max(0)
                n = root[b]
                ext[n] = [np.minimum(ext[n][0], lo), np.maximum(ext[n][1], hi)] if n in ext else [lo, hi]
            extras["objects_extent"] = {k: [v[0].round(1).tolist(), v[1].round(1).tolist()] for k, v in ext.items()}
        except Exception as exc:
            extras["objects_extent_error"] = repr(exc)[:200]
        # agentview calibration (world frame), for marker overlays and pixel pointing
        size = self.FRAME_SIZE
        # robosuite.utils.camera_utils' math (that module imports h5py, absent in PEAR's env)
        def calib(cam_name):
            cam_id = sim.model.camera_name2id(cam_name)
            f = 0.5 * size / np.tan(float(sim.model.cam_fovy[cam_id]) * np.pi / 360.0)
            K = np.array([[f, 0.0, size / 2.0], [0.0, f, size / 2.0], [0.0, 0.0, 1.0]])
            pose = np.eye(4)
            pose[:3, :3] = np.asarray(sim.data.cam_xmat[cam_id]).reshape(3, 3)
            pose[:3, 3] = np.asarray(sim.data.cam_xpos[cam_id])
            pose = pose @ np.diag([1.0, -1.0, -1.0, 1.0])  # MuJoCo camera axes -> x right, y down, z forward
            K4 = np.eye(4)
            K4[:3, :3] = K
            return K, pose, K4 @ np.linalg.inv(pose)

        K, pose, w2p = calib("agentview")
        extras["K"] = K.tolist()
        extras["cam_pose"] = pose.tolist()  # camera -> world
        extras["world_to_pixel"] = w2p.tolist()
        try:
            _, _, w2p_wrist = calib("robot0_eye_in_hand")
            extras["wrist_world_to_pixel"] = w2p_wrist.tolist()
        except Exception:
            pass
        # agentview depth (meters along the optical axis), raw orientation (like the observation, before the 180-degree
        # rotation the model sees): lets a pointed pixel become a 3D point, as an RGB-D camera would
        try:
            _, zbuf = sim.render(width=size, height=size, camera_name="agentview", depth=True)
            extent = float(sim.model.stat.extent)
            near = float(sim.model.vis.map.znear) * extent
            far = float(sim.model.vis.map.zfar) * extent
            depth = near / (1.0 - zbuf * (1.0 - near / far))
            extras["depth"] = np.asarray(depth, dtype=np.float32)
        except Exception as exc:
            extras["depth_error"] = repr(exc)[:200]
        # robot self-mask in agentview (a real robot filters itself out of its depth data from its own kinematics)
        try:
            seg = sim.render(width=size, height=size, camera_name="agentview", segmentation=True)
            seg = np.asarray(seg)
            model = sim.model
            robot_geoms = []
            for gid in range(model.ngeom):
                body = model.body_id2name(int(model.geom_bodyid[gid])) or ""
                if body.startswith(("robot0_", "gripper0_", "mount0_")):
                    robot_geoms.append(gid)
            ids = seg[..., 1] if seg.ndim == 3 else seg
            types = seg[..., 0] if seg.ndim == 3 else None
            mask = np.isin(ids, robot_geoms)
            if types is not None:
                mask &= types == 5  # mjOBJ_GEOM
            extras["robot_mask"] = np.packbits(mask)
        except Exception as exc:
            extras["robot_mask_error"] = repr(exc)[:200]
        base_pos, base_rot = MotionController._base(scene)
        extras["base_pos"] = base_pos.tolist()
        extras["base_rot"] = base_rot.tolist()
        obs = env._get_observations()
        extras["eef_world"] = np.asarray(obs["robot0_eef_pos"], dtype=float).tolist()
        # table height: the highest table-like body's top is not exposed uniformly across LIBERO scenes, so use
        # the table geom named in the arena when there is one
        try:
            table_z = None
            for gname in sim.model.geom_names if hasattr(sim.model, "geom_names") else []:
                if gname and "table" in gname and ("top" in gname or "collision" in gname or "visual" in gname):
                    gid = sim.model.geom_name2id(gname)
                    top = float(sim.data.geom_xpos[gid][2] + sim.model.geom_size[gid][2])
                    table_z = top if table_z is None else max(table_z, top)
            extras["table_z_world"] = table_z
        except Exception:
            extras["table_z_world"] = None
        return extras
