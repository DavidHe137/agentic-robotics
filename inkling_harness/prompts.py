"""System prompts, observation text and action-format instructions for the harness variants.

Everything here is a pure function of the variant config, so the system prompt is fixed for an episode and stays
the cached prefix of every call.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PEAR_ROOT = Path(os.environ.get("PEAR_ROOT", "/opt/pear"))


# ------------------------------------------------------------------------------------------------------------------
# action formats
# ------------------------------------------------------------------------------------------------------------------
ACTION_TEXT = {
    "delta_json": (
        "## ACTION\n\nReply with the change of every quantity, as one fenced json block at the very end:\n\n"
        "```json\n{\"arm\": {\"x\": dx, \"y\": dy, \"z\": dz, \"roll\": 0, \"pitch\": 0, \"yaw\": dyaw}, "
        "\"gripper\": {\"width\": dw}}\n```\n\n"
        "x, y, z in cm; roll, pitch, yaw in radians; 0 leaves a quantity as it is. A positive width change opens the "
        "gripper all the way, a negative one closes it all the way, 0 keeps it."
    ),
    "abs_json": (
        "## ACTION\n\nReply with where the tool point should go, as absolute coordinates in the base frame, in one "
        "fenced json block at the very end:\n\n"
        "```json\n{\"x\": 52.0, \"y\": -3.5, \"z\": 12.0, \"gripper\": \"open\"}\n```\n\n"
        "x, y, z in cm (the same frame as the state). gripper is \"open\", \"close\" or \"keep\". You may add "
        "\"yaw\" (radians, absolute) to turn the gripper; leave it out to keep the current yaw."
    ),
    "compact": (
        "## ACTION\n\nEnd your reply with exactly one line:\n\nMOVE dx dy dz dyaw GRIP\n\n"
        "dx dy dz: how far to move the tool point, in cm, in the base frame. dyaw: turn in radians (usually 0). "
        "GRIP: open, close or keep. Example: MOVE 0 0 -6 0 keep"
    ),
    "chunk": (
        "## ACTION\n\nEnd your reply with 1 to {max_chunk} lines, executed in order before you see the next images:\n\n"
        "MOVE dx dy dz dyaw GRIP\n\n"
        "dx dy dz: how far to move the tool point, in cm, in the base frame. dyaw: turn in radians (usually 0). "
        "GRIP: open, close or keep (applied during that move). Execution stops early if the arm hits something. "
        "Use several lines for a sequence you are sure of (e.g. descend, close, lift) and one line when you need to "
        "look again.\nExample:\nMOVE 0 0 -8 0 keep\nMOVE 0 0 0 0 close\nMOVE 0 0 10 0 keep"
    ),
    "point": (
        "## ACTION\n\nEnd your reply with exactly one line:\n\nPOINT u v z GRIP\n\n"
        "u v: a pixel in the agentview image (u from the left edge, v from the top edge, 0..511). z: the height in "
        "cm (base frame, same as the state's z) the tool point should go to. The robot moves the tool point to the "
        "spot that is seen at pixel (u, v) at height z. GRIP: open, close or keep. To go straight down or up, point at "
        "the gripper's own red-marked pixel with a new z. Example: POINT 240 300 15 open"
    ),
    "point_depth": (
        "## ACTION\n\nEnd your reply with exactly one line:\n\nPOINT u v h GRIP\n\n"
        "u v: a pixel in the agentview image (u from the left edge, v from the top edge, 0..511) on the thing you want to "
        "reach. The camera measures depth, so the robot knows the 3D point of the surface you pointed at. The tool point "
        "moves straight over that point, to h cm above it (h may be negative to go below the visible top, e.g. to grip a "
        "can halfway down). GRIP: open, close or keep. The next observation tells you the 3D point and its height above "
        "the table, so you learn how tall things are.\n"
        "Examples: hover over a can: POINT 240 300 12 open. Grip a 10 cm can pointed at its top: POINT 240 300 -4 open, "
        "then close. To close or open in place, point at the same spot with the same h and change GRIP."
    ),
    "point_depth_or_move": (
        "## ACTION\n\nEnd your reply with exactly one line, in either form:\n\n"
        "POINT u v h GRIP  - u v: an agentview pixel (0..511 from the left / top edge) on the thing you want to reach. The "
        "camera measures depth, so the tool point moves straight over the 3D surface point seen there, to h cm above it "
        "(h may be negative, to grip below an object's visible top).\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm in the base frame and turn by dyaw radians.\n\n"
        "GRIP: open, close or keep. Use POINT to go to things you can see, MOVE for straight up/down moves, small "
        "corrections and closing/opening in place (MOVE 0 0 0 0 close). The next observation reports the 3D point you "
        "pointed at and its height above the table.\nExample: POINT 240 300 12 open"
    ),
    "skills": (
        "## ACTION\n\nEnd your reply with exactly one action line. Pixels (u, v) are in the agentview image, 0..511 from the "
        "left / top edge. The camera measures depth, so the robot knows the 3D surface point at any pixel you name.\n\n"
        "PICK u v d  - grasp the object seen at pixel (u, v): open, go over it, lower the fingertips to d cm below the "
        "surface you pointed at, close, lift 15 cm. Point at the middle of the object's top for cans, boxes and bottles "
        "(d about 3; half the object's height is a good d), and at the rim nearest the robot for bowls, plates and mugs (d about 2).\n"
        "PLACE u v h  - carry what you hold over the surface seen at pixel (u, v), lower until the fingertips are h cm "
        "above that surface (h about 4; more for tall objects), open, go up 10 cm.\n"
        "POINT u v h GRIP  - move the tool point straight over the surface at pixel (u, v), h cm above it (h may be "
        "negative), with GRIP open, close or keep. Use it for drawers, knobs, pushing.\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm (base frame), turn by dyaw radians; for small corrections, "
        "pulling a drawer, and closing or opening in place (MOVE 0 0 0 0 close).\n\n"
        "After an action, check \"holding\" and the images: if a PICK missed, PICK again at a corrected pixel or depth.\n"
        "Example: PICK 240 300 3"
    ),
    "skills2": (
        "## ACTION\n\nEnd your reply with exactly one action line. Pixels (u, v) are in the agentview image, 0..511 from the "
        "left / top edge. The camera measures depth, so the robot knows the 3D surface point at any pixel you name.\n\n"
        "PICK u v d  - grasp the object seen at pixel (u, v): go over it with the gripper open, lower the fingertips to d cm "
        "below the surface you pointed at, close, lift 10 cm. The fingers open and close along the y axis, i.e. left-right in "
        "agentview, so they straddle whatever is at the pixel from its left and right sides.\n"
        "  - Cans, boxes, bottles, cartons: point at the middle of the object's top, d about 3 (about half its height).\n"
        "  - Bowls, mugs, pots, baskets: point at the rim's LEFT or RIGHT edge as seen in agentview (never the near or far "
        "edge, and never the middle), d about 2, so one finger goes inside the wall and one outside.\n"
        "PLACE u v h  - carry what you hold over the surface seen at pixel (u, v), lower until the fingertips are h cm above "
        "that surface (h about 5, more for tall objects), open, go up.\n"
        "POINT u v h GRIP  - move the tool point straight over the surface at pixel (u, v), h cm above it (h may be "
        "negative), with GRIP open, close or keep. For drawers, knobs, buttons and pushing.\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm (base frame), turn by dyaw radians; for small corrections, pulling "
        "a drawer, and closing or opening in place (MOVE 0 0 0 0 close).\n\n"
        "After each action, read \"holding\" and the reported 3D point: if a PICK missed, PICK again with a corrected pixel "
        "or depth instead of repeating it. Each action spends limited motor time, so a PICK then a PLACE is the fastest way "
        "to move an object.\nExample: PICK 240 300 3"
    ),
    "skills_ray": (
        "## ACTION\n\nEnd your reply with exactly one action line. Pixels (u, v) are in the agentview image, 0..511 from the "
        "left / top edge. The camera has no depth: you name a pixel and a height z (cm, base frame, same as the state's z), "
        "and the robot goes to the spot that is seen at that pixel at that height. Because agentview looks down at an angle, "
        "a point high above an object appears higher up in the image than the object itself.\n\n"
        "PICK u v z  - grasp: go over the spot with the gripper open, lower the fingertips to height z there, close, lift 10 cm. "
        "The fingers open and close along the y axis (left-right in agentview).\n"
        "PLACE u v z  - carry what you hold over the spot, lower the fingertips to height z, open, go up.\n"
        "POINT u v z GRIP  - move the tool point to the spot at height z, with GRIP open, close or keep. For drawers, knobs, "
        "buttons and pushing.\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm (base frame), turn by dyaw radians; for small corrections, pulling "
        "a drawer, and closing or opening in place (MOVE 0 0 0 0 close).\n\n"
        "After each action, check the gripper and the images: if a PICK missed, PICK again with a corrected pixel or height "
        "instead of repeating it. Each action spends limited motor time, so a PICK then a PLACE is the fastest way to move "
        "an object.\nExample: PICK 240 300 3"
    ),
    "skills_abs": (
        "## ACTION\n\nEnd your reply with exactly one action line. x y z are absolute tool-point positions in cm, in the base "
        "frame (the same frame as the state).\n\n"
        "PICK x y z  - grasp: go over (x, y) with the gripper open, lower the fingertips to height z, close, lift 10 cm. "
        "The fingers open and close along the y axis.\n"
        "PLACE x y z  - carry what you hold over (x, y), lower the fingertips to height z, open, go up.\n"
        "POINT x y z GRIP  - move the tool point to (x, y, z), with GRIP open, close or keep. For drawers, knobs, buttons "
        "and pushing.\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm (base frame), turn by dyaw radians; for small corrections, pulling "
        "a drawer, and closing or opening in place (MOVE 0 0 0 0 close).\n\n"
        "After each action, check the gripper and the images: if a PICK missed, PICK again with a corrected position "
        "instead of repeating it. Each action spends limited motor time, so a PICK then a PLACE is the fastest way to move "
        "an object.\nExample: PICK 52 -4 3"
    ),
    "point_or_move": (
        "## ACTION\n\nEnd your reply with exactly one line, in either form:\n\n"
        "POINT u v z GRIP  - move the tool point to the spot seen at agentview pixel (u, v) (0..511 from the left / "
        "top edge), at height z cm (base frame).\n"
        "MOVE dx dy dz dyaw GRIP  - move by dx dy dz cm in the base frame and turn by dyaw radians.\n\n"
        "GRIP: open, close or keep. Use POINT to travel to something you can see, MOVE for small corrections and "
        "straight up/down moves. Example: POINT 240 300 15 open"
    ),
}


MARK_TEXT = ("\nMARK u v [u v ...]  - does not move the robot: draws numbered cyan rings at up to 4 pixels in the "
             "next agentview image and reports the 3D surface point under each. Use it to check that a pixel is really on "
             "the object (or rim edge) you mean before a PICK or PLACE; it costs no motor time. Example: MARK 300 520 410 600")


PROPOSALS_TEXT = ("\nEvery observation lists the objects a depth camera finds on the table, numbered #1, #2, ... in agentview, "
                  "with their size and height. In PICK, PLACE, POINT, GRASP and MARK you can write #k instead of a pixel "
                  "pair (its center), or \"#k left\" / \"#k right\" for its left / right edge: e.g. PICK #3 3, PICK #2 left 2 "
                  "for a bowl's rim, PLACE #5 5 (h about 2 for a bowl or plate held by its rim, since it hangs below the "
                  "fingers). Numbers stay with an object from turn to turn. Large items such as a cabinet, stove or basket also appear; touching "
                  "objects may merge into one entry, and then use pixels.")
ZOOM_TEXT = ("\nZOOM u v  - does not move the robot: shows a 4x magnified crop of agentview around pixel (u, v), with "
             "agentview pixel coordinates along its edges. Use it to read labels, tell similar objects apart, and find exact "
             "pixels of small targets (handles, rims) before acting. Example: ZOOM 300 520")
GRASP_SKILL_TEXT = ("\nGRASP u v d  - like PICK but without the lift: the fingers close on what is at the pixel and stay there. Use "
              "it for drawer handles and knobs, then MOVE to pull, push or turn (e.g. pull a drawer open by moving 10-15 cm "
              "straight away from the cabinet front).")


VIEW_TEXT = (
    "\n\nYou choose how you see. Add an optional \"view\" key to the json to set the next observation's images: "
    "\"agentview\" and \"wrist\" take 256, 512 or 1024 (pixels per side; 512 by default; a larger image shows finer detail "
    "but costs more), and \"crop\" adds one extra image, a magnified patch of a camera you want to look at again: "
    "{\"camera\": \"agentview\" or \"wrist\", \"box\": [x0, y0, x1, y1]} with fractions 0..1 of the image's width "
    "and height from its left / top edge. The settings stay until you change them; a crop is shown once. To only look, "
    "send all-zero deltas with a view. Example:\n"
    "```json\n{\"arm\": {\"x\": 0, \"y\": 0, \"z\": -3, \"roll\": 0, \"pitch\": 0, \"yaw\": 0}, \"gripper\": {\"width\": 0}, "
    "\"view\": {\"agentview\": 1024, \"crop\": {\"camera\": \"agentview\", \"box\": [0.4, 0.4, 0.6, 0.6]}}}\n```"
)


def action_text(cfg: dict[str, Any]) -> str:
    if cfg["action_format"] == "skills" and cfg.get("skill_version", 1) >= 2:  # v3 runs the same text
        text = ACTION_TEXT["skills2"]
        if cfg.get("skill_version", 1) >= 4:
            old_place = ("lower until the fingertips are h cm above "
                         "that surface (h about 5, more for tall objects), open, go up.")
            assert old_place in text
            text = text.replace(old_place, "lower until the BOTTOM of the held object is h cm above that surface (h about 1; "
                                "the robot accounts for how far the object hangs below the fingers), open, go up. Point "
                                "at the CENTER of the target (plate, basket, tray, bowl, top of a cabinet).")
        if cfg.get("mark"):
            text = text.replace("\n\nAfter each action", MARK_TEXT + "\n\nAfter each action")
        if cfg.get("proposals"):
            text = text.replace("\n\nAfter each action", PROPOSALS_TEXT + "\n\nAfter each action")
        if cfg.get("zoom"):
            text = text.replace("\n\nAfter each action", ZOOM_TEXT + "\n\nAfter each action")
        if cfg.get("grasp_skill"):
            text = text.replace("\nPLACE u v h", GRASP_SKILL_TEXT.rstrip() + "\nPLACE u v h", 1)
    else:
        text = ACTION_TEXT[cfg["action_format"]]
    if cfg.get("agent_size"):
        text = text.replace("0..511", f"0..{cfg['agent_size'] - 1}")
    if cfg.get("dynamic_res") and cfg["action_format"] == "delta_json":
        text += VIEW_TEXT
    return text.replace("{max_chunk}", str(cfg.get("max_chunk", 4)))


# ------------------------------------------------------------------------------------------------------------------
# system prompts
# ------------------------------------------------------------------------------------------------------------------
def pear_system(cfg, instruction: str) -> str:
    """PEAR's own system prompt and LIBERO environment section, untouched (with the delta_json format)."""
    from pear.agent_loop.protocol import JsonBlockProtocol
    from pear.envs.libero.env import LiberoEnv

    template = (PEAR_ROOT / "pear" / "envs" / "system_prompt.md").read_text()
    return JsonBlockProtocol.system_prompt(template, LiberoEnv.ENVIRONMENT_PROMPT, instruction)


FRAMES = """## FRAMES
- State positions are the tool point (between the fingertips) in the robot's base frame, in cm: +x is forward (away from the robot base), +y is the robot's left, +z is up.
- agentview is a fixed camera looking at the robot from the front: the robot base is at the top of the image; +x points toward the bottom of the image and +y toward the image's left. Height (+z) shows as moving up the image, foreshortened.
- wrist is a camera on the gripper looking down past the fingers: with yaw 0, +x points toward the top of the wrist image and +y toward its right. Whatever is centered in the wrist image is under the fingers.{scale}"""

SCALE_TEXT = """
- Scale: the table top is at z = {table:.0f} cm. In agentview, near the gripper 1 cm is about {ppc:.0f} pixels. Small objects (cans, bowls, mugs) are 4-10 cm across; LIBERO scenes are about 60 cm across."""

MARKER_TEXT = """
- The red ring in agentview marks the tool point, and the observation gives its pixel. Compare it with the pixel of your target to see how far and which way to go."""

GRID_TEXT = """
- agentview has a white pixel grid every 64 pixels, labelled in yellow along the top and left edges."""

GRIPPER = """## GRIPPER
- "close" closes the fingers all the way and "open" opens them all the way (8 cm). A closed gripper reads about 0 cm wide; if it stays wider after closing, something is between the fingers.{grasp}
- Grasp an object at its middle or rim: put the open fingers around it (lower the tool point to a few cm above the table for small objects), then close. Then lift and check that the object came along."""

GRASP_TEXT = """
- The observation says "holding: yes" when the fingers are closed on an object. Trust it instead of judging the grasp from the images."""

STRATEGY = """## HOW TO WORK
- First turn: name the target object and the destination, and where they are relative to the gripper. Then plan the steps: above the object -> down -> close -> up -> above the destination -> down -> open -> up.
- Each turn: check the result of the last action in one or two sentences, then pick the next step. Move far in one action (10-30 cm) when far, and use 1-3 cm moves only for final alignment.
- If a move ends "stopped", the arm touched something: go up a few cm and correct.
- Be decisive. Estimate once and act; the next images show what happened, so you do not need to re-check frames, re-derive axes, or double-check numbers you already wrote.
- Articulated objects: to open a drawer, put the fingers around or behind its handle, close, and pull straight out; to close one, push its front. To turn a stove knob, grasp it and turn (dyaw), or push it sideways. To push something, close the gripper and move through it."""


WRIST_OLD = "Whatever is centered in the wrist image is under the fingers."
WRIST_NEW = ("The wrist camera sits behind the fingers and looks down and slightly forward: the black finger pads are at the "
             "bottom edge of the wrist image. The spot on the table straight below the fingertips is a little below the image "
             "center when the gripper is high, and moves toward the bottom edge as the gripper gets lower; so close to an "
             "object, something centered in the wrist image is in front of the fingers (+x), not between them.")

DROP_TEXT = """
- A red line in both images runs from the tool point (small red dot) straight down to the table (red ring at its lower end). The gripper is above an object exactly when the ring at the bottom of the line sits on that object in agentview; in the wrist image the line shows where the fingers will come down. Compare the ring with your target to see which way and how far to move."""

RECIPES = """## GRASP RECIPES (table top is the reference)
- Bowls and plates: grasp the rim, not the center. Put the ring of the red line on the rim nearest the gripper, lower until the fingertips are 1-2 cm above the table, close.
- Cans, bottles, boxes, cartons: put the ring on the object's center, lower until the fingertips are about halfway up the object (2-4 cm above the table for most), close.
- Mugs: grasp the rim like a bowl, or the body like a can.
- Placing: carry the object at 15-20 cm above the table, put the ring on the destination's center, lower until the object is 2-4 cm above the destination, open, then go up.
- After closing, read "holding". If it says no, open, go up 5 cm, re-center and retry lower; do not repeat the same grasp."""

SCENE_LIST = """## FIRST TURN
On the first turn, before acting, list every object you see in agentview with its pixel (u, v) and a few words on its shape and color, then say which one the task means and why. Object labels are hard to read from far away: if two candidates are similar, POINT over one at about 10 cm with GRIP keep and read its label in the wrist image before picking. Do not re-list the scene on later turns."""

BUDGET = """## TIME LIMIT
The episode has a fixed motor-time budget that every move spends, and it ends without success when it runs out. A 20 cm move costs about as much as two 3 cm moves, so make long moves in one action, combine the gripper command with a move when you can, and do not make moves you will have to undo."""


def system_prompt(cfg: dict[str, Any], instruction: str, calib, first: dict[str, Any]) -> str:
    style = cfg.get("prompt", "guided")
    if style == "pear":
        text = pear_system(cfg, instruction)
        if cfg["action_format"] != "delta_json":
            # PEAR's ACTION and RESPONSE FORMAT sections, swapped for this format
            head = text.split("## ACTION")[0]
            tail = text.split("## RESPONSE FORMAT")[1].split("\n\n", 2)[-1]
            text = head + action_text(cfg) + "\n\n" + tail
        return text

    if style == "bare":
        return ("You control a Franka Panda robot arm with a parallel gripper. Each turn you get "
                + ("the tool point's position, the gripper width and " if cfg.get("proprio", True) else "")
                + "camera images, and you reply with one action. Positions are in cm in the robot's base frame: "
                "+x forward, +y left, +z up; yaw is in radians.\n\n" + action_text(cfg) + f"\n\n## TASK\n\n{instruction}\n")

    scale = ""
    if cfg.get("scale") and calib is not None and calib.table_z_cm is not None:
        ppc = calib.px_per_cm([first["state"]["arm"][k] for k in ("x", "y", "z")])
        scale += SCALE_TEXT.format(table=calib.table_z_cm, ppc=ppc)
    if cfg.get("drop_line"):
        scale += DROP_TEXT
    elif cfg.get("marker"):
        scale += MARKER_TEXT
    if cfg.get("grid"):
        scale += GRID_TEXT
    parts = [
        "You control a Franka Panda robot arm with a parallel gripper, in a tabletop simulator, to do one task. "
        + ("Each turn you get the robot's state and its camera images, and you reply with one action. " if cfg.get("proprio", True) else
         "Each turn you get the robot's camera images (no joint or tool-point readings), and you reply with one action. ")
        + "The episode ends by itself the moment the task is done; while observations keep coming, it is not done.",
        FRAMES.format(scale=scale).replace(WRIST_OLD, WRIST_NEW) if cfg.get("wrist_fix") else FRAMES.format(scale=scale),
        GRIPPER.format(grasp=GRASP_TEXT if cfg.get("grasp_signal") else ""),
    ]
    if cfg.get("strategy", True):
        parts.append(STRATEGY)
    if cfg.get("recipes"):
        rec = RECIPES if cfg.get("grasp_signal") else RECIPES.replace(
            'read "holding". If it says no', "check the gripper width and the wrist image. If nothing is between the fingers")
        if not cfg.get("drop_line"):  # no red line to aim with
            rec = rec.replace("Put the ring of the red line on", "Put the fingers over").replace("put the ring on", "put the fingers over")
        parts.append(rec)
    if cfg.get("budget_note"):
        parts.append(BUDGET)
    if cfg.get("scene_list"):
        parts.append(SCENE_LIST)
    if cfg.get("extra_system"):
        parts.append(cfg["extra_system"])
    parts.append(action_text(cfg))
    parts.append(f"## TASK\n\n{instruction}")
    return "\n\n".join(parts) + "\n"


# ------------------------------------------------------------------------------------------------------------------
# per-turn text
# ------------------------------------------------------------------------------------------------------------------
PEAR_REMINDER = "The current camera frames follow. End your response with one json block containing the next action."


def observation_text(cfg, state, extras, calib, outcome, note) -> tuple[str, tuple[float, float] | None]:
    uv = None
    pos = [state["arm"][k] for k in ("x", "y", "z")]
    if calib is not None:
        u, v, _ = calib.project(pos)
        uv = (u, v)
    if cfg.get("prompt", "guided") == "pear" and not cfg.get("obs_extras"):
        reminder = PEAR_REMINDER if cfg["action_format"] == "delta_json" else "The current camera frames follow."
        return json.dumps(state) + "\n\n" + reminder, uv
    a = state["arm"]
    lines = []
    if outcome:
        lines.append(f"Last action: {outcome}" + (" (the arm touched something)" if outcome == "stopped" else ""))
    if cfg.get("proprio", True):
        lines.append(f"Tool point: x={a['x']:.1f} y={a['y']:.1f} z={a['z']:.1f} cm, yaw={a['yaw']:.2f} rad")
        if cfg.get("scale") and calib is not None and calib.table_z_cm is not None:
            lines[-1] += f" ({a['z'] - calib.table_z_cm:.1f} cm above the table)"
        w = state["gripper"]["width"]
        g = "open" if w > 7.0 else ("closed" if w < 0.3 else "partly closed")
        gl = f"Gripper: {g}, {w:.1f} cm wide"
        if cfg.get("grasp_signal"):
            held = extras.get("held")
            gl += f"; holding: {'yes' if held else 'no'}"
        lines.append(gl)
    if not lines:
        lines.append("New camera frames:")
    if uv is not None and cfg.get("agent_size"):
        uv = (uv[0] * cfg["agent_size"] / 512, uv[1] * cfg["agent_size"] / 512)
    if cfg.get("drop_line") and uv is not None:
        lines.append(f"Tool point in agentview: pixel ({uv[0]:.0f}, {uv[1]:.0f}) (red dot; the red line drops to the table)")
    elif cfg.get("marker") and uv is not None:
        lines.append(f"Tool point in agentview: pixel ({uv[0]:.0f}, {uv[1]:.0f}) (red ring)")
    if note:
        lines.append(note)
    return "\n".join(lines), uv


def action_log_text(action_log: list[str], cfg) -> str:
    if not action_log:
        return "This is the first turn."
    keep = action_log[-cfg.get("log_len", 12):]
    return "Your earlier actions, oldest first:\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(keep)) + "\n\nNow:"


def describe_action(text: str, actions, outcomes, cfg) -> str:
    parts = []
    for a, o in zip(actions, outcomes):
        arm = a["arm"]
        g = a["gripper"]["width"]
        gw = "open" if g > 0 else ("close" if g < 0 else "keep")
        parts.append(f"move ({arm['x']:+.1f}, {arm['y']:+.1f}, {arm['z']:+.1f}) cm, yaw {arm['yaw']:+.2f}, {gw} -> {o}")
    # the model's own one-line intent, if it wrote one
    intent = ""
    for line in text.strip().splitlines():
        if line.lower().startswith(("step:", "plan:", "intent:")):
            intent = " [" + line.strip()[:120] + "]"
    return "; ".join(parts) + intent


def parse_fix_text(cfg, err: str) -> str:
    if cfg.get("done_hint"):
        return (f"Your last reply had no valid action ({err}), so nothing moved. If you think the task is done, it is "
                f"not: the episode ends by itself the moment the task is done. Something is still off (for example the "
                f"object is not fully on or inside the target, or a drawer is not open far enough). Look at the images "
                f"again, find what is wrong, and reply with an action.")
    return (f"Your last reply had no valid action ({err}), so nothing moved. Reply again with a short reasoning and "
            f"the action in the required format.")
