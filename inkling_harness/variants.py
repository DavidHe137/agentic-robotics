"""Harness variants. Each is a flat config; later ones are written as diffs on earlier ones."""

from __future__ import annotations

BASE = {
    "prompt": "guided",          # pear | guided
    "action_format": "delta_json",  # delta_json | abs_json | compact | chunk | point | point_or_move
    "history": "full",           # full (whole conversation, cached) | stateless (system + action log + current obs)
    "keep_thinking": True,       # past thinking stays in the conversation
    "cameras": ["agentview", "wrist"],
    "img_size": 512,
    "scale": False,              # table height + px/cm in the prompt, height above table in the state
    "marker": False,             # red ring at the tool point in agentview, and its pixel in the text
    "grid": False,               # pixel grid on agentview
    "grasp_signal": False,       # "holding: yes/no" from finger contacts
    "strategy": True,            # the HOW TO WORK section
    "effort": 0.9,               # tml renderer reasoning effort, [0, 1)
    "max_tokens": 8192,          # per turn
    "temperature": 1.0,
    "max_rounds": 30,
    "max_bad": 3,
}

V: dict[str, dict] = {}


def add(name: str, parent: str | None = None, **kw) -> None:
    cfg = dict(BASE if parent is None else V[parent])
    cfg.update(kw)
    cfg["name"] = name
    V[name] = cfg


# zero-shot baseline: PEAR's prompt and action protocol as is
add("v0_pear", prompt="pear", strategy=False)
# our framing, same action protocol
add("v1_guided")
add("v2_guided_obs", "v1_guided", scale=True, marker=True, grasp_signal=True)
# action representations, on top of v2
add("v3_abs", "v2_guided_obs", action_format="abs_json")
add("v4_compact", "v2_guided_obs", action_format="compact")
add("v5_chunk", "v2_guided_obs", action_format="chunk", max_chunk=4)
add("v6_point", "v2_guided_obs", action_format="point_or_move", grid=True)
# reasoning caps
add("v7_low_effort", "v2_guided_obs", effort=0.3)
add("v8_cap2k", "v2_guided_obs", max_tokens=2048)
# context framing
add("v9_stateless", "v2_guided_obs", history="stateless")
add("v10_no_think_hist", "v2_guided_obs", keep_thinking=False)
add("v11_agentview_256", "v2_guided_obs", img_size=256)

# round 2: fixes from round-1 transcripts (wrist-camera offset, grasp heights, step budget), drop-line overlay
add("v12_fixed", "v2_guided_obs", wrist_fix=True, recipes=True, budget_note=True)
add("v13_drop", "v12_fixed", drop_line=True, marker=False)
add("v14_drop_cap", "v13_drop", max_tokens=2048, force_answer=True)
add("v15_drop_abs", "v13_drop", action_format="abs_json")
# round 3: pixel pointing with depth (RGB-D camera), plus MOVE for fine moves
add("v16_point_depth", "v13_drop", action_format="point_depth_or_move")
add("v17_point_depth_cap", "v16_point_depth", max_tokens=2048, force_answer=True)
# round 4: pick/place skills over depth pointing (the harness runs approach, grasp, lift)
add("v18_skills", "v13_drop", action_format="skills", recipes=False)
add("v19_skills_cap", "v18_skills", max_tokens=2048, force_answer=True)
# round 5: cheaper skill sequences, finger-axis-aware grasp guidance
add("v20_skills2", "v18_skills", skill_version=2, budget_note=True)
add("v21_skills2_eff05", "v20_skills2", effort=0.5)
add("v22_skills2_cap4k", "v20_skills2", max_tokens=4096, force_answer=True)
# round 6: waypoints that blend instead of stopping at rest
add("v23_skills3", "v20_skills2", skill_version=3)
add("v24_skills3_eff05", "v23_skills3", effort=0.5)
add("v25_skills3_eff05_loop", "v24_skills3_eff05", loop_notes=True)
add("v26_skills3_eff05_scene", "v25_skills3_eff05_loop", scene_list=True)
add("v27_skills3_eff01_loop", "v25_skills3_eff05_loop", effort=0.1)
# round 7: pointing precision: MARK (check pixels without moving), agentview upscaled to 1024 (676 image tokens)
add("v28_mark", "v27_skills3_eff01_loop", mark=True)
add("v29_av1024", "v27_skills3_eff01_loop", agent_size=1024)
add("v30_mark_av1024", "v28_mark", agent_size=1024)
add("v31_mark_av1024_eff05", "v30_mark_av1024", effort=0.5)
# round 8: no loop notes, "not done yet" feedback, 40 rounds
add("v32_av1024_done", "v30_mark_av1024", loop_notes=False, done_hint=True, max_rounds=40)
add("v33_av1024_done_eff05", "v32_av1024_done", effort=0.5)
add("v34_av1024_done_t06", "v32_av1024_done", temperature=0.6)
add("v35_av1024_done_nomark", "v32_av1024_done", mark=False)
# final candidates (chosen on the dev tasks before any held-out run); v36 = v33 with the MARK parsing fix
add("v36_final_eff05", "v33_av1024_done_eff05")
add("v37_final_eff01", "v32_av1024_done")
# after the first held-out run: more effort, ZOOM, GRASP (handles)
add("v38_zoom_grasp", "v36_final_eff05", zoom=True, grasp_skill=True)
add("v39_eff07", "v36_final_eff05", effort=0.7)
add("v40_eff09", "v36_final_eff05", effort=0.9)
add("v41_zoom_grasp_eff07", "v38_zoom_grasp", effort=0.7)
# round 10: depth-based object proposals (numbered objects, PICK #k)
add("v42_proposals", "v36_final_eff05", proposals=True, table_from_depth=True)
add("v43_proposals_grasp", "v42_proposals", grasp_skill=True)
add("v44_proposals2", "v43_proposals_grasp", stable_ids=True)  # robot self-mask, stable ids, bowl place height
add("v45_proposals2_eff07", "v44_proposals2", effort=0.7)


def get(name: str) -> dict:
    return dict(V[name])

# placement: PLACE h is the gap under the held object, the harness adds the hang measured at PICK
add("v46_place_auto", "v36_final_eff05", skill_version=4)
add("v47_place_auto_av", "v46_place_auto", table_from_depth=True)
# agentview rendered at 1024 natively (not upscaled from 512), wrist kept at 512: labels become legible
add("v48_native1024", "v36_final_eff05", native_frame=1024, wrist_size=512)
add("v49_native1024_place", "v46_place_auto", native_frame=1024, wrist_size=512)
# a generic grocery-shape prior (the model took "alphabet soup" for a box and picked cream cheese or butter)
OBJECT_SHAPES = ("## OBJECTS\nGrocery items keep their real-world shapes: soups and sauces in cans (alphabet soup, tomato sauce) "
                 "are cylinders; cream cheese, butter and chocolate pudding are small boxes; milk and orange juice are "
                 "cartons; ketchup, BBQ sauce and salad dressing are bottles. Narrow the candidates by shape first, then by "
                 "color and label.")
add("v50_shapes", "v46_place_auto", extra_system=OBJECT_SHAPES)

# native control (David, 2026-12-14): PEAR's delta actions only; the model sees the images and PEAR's state (tool pose and
# gripper width), nothing derived from depth, segmentation or contacts: no MARK, no "holding", no table height or px/cm
NATIVE = dict(prompt="guided", action_format="delta_json", scale=False, marker=False, grid=False, grasp_signal=False,
              drop_line=False, mark=False, proposals=False, table_from_depth=False)
add("n0_pear", "v0_pear")                                   # control: PEAR's prompt as is
add("n1_guided", "v12_fixed", **NATIVE, effort=0.5)         # our prompt (wrist fix, recipes, budget note)
add("n2_guided_1024", "n1_guided", agent_size=1024)         # agentview upscaled (no new information)
add("n3_done", "n2_guided_1024", done_hint=True, loop_notes=False, max_rounds=40)  # "you're not done" feedback
add("n4_done_eff01", "n3_done", effort=0.1)
add("n5_done_compact", "n3_done", action_format="compact")  # the same deltas as one text line
add("n6_done_drop", "n3_done", drop_line=True)              # red line from the tool point to the table (camera calibration only)
# the model picks each camera's resolution, and can ask for a magnified crop of a patch (David's suggestion)
add("n7_done_view", "n3_done", agent_size=None, dynamic_res=True)
add("n8_done_view_drop", "n7_done_view", drop_line=True)

# native ablation ladder (2026-12-15): one change at a time against n3_done (images + PEAR state, delta actions, effort 0.5)
add("L0_control", "n3_done")
add("X1_abs", "L0_control", action_format="abs_json")              # absolute tool-point targets instead of deltas
add("L2_no_proprio", "L0_control", proprio=False)                  # no tool pose or gripper width in the text
add("L3_no_wrist", "L0_control", cameras=["agentview"])            # agentview only
add("L4_av512", "L0_control", agent_size=None)                     # agentview at its native 512 px, not upscaled
add("L5_eff01", "L0_control", effort=0.1)                          # less reasoning
add("X2_point_nodepth", "L0_control", action_format="point_or_move")  # pixel + height ray (camera calibration, no depth)
# aligned with the Research Plan ladder: strip one component of n3 at a time, plus the fully bare config
add("L1_bare_prompt", "L0_control", prompt="bare")                 # task, action spec, one line on units
add("L7_window3", "L0_control", window=3)                          # only the last 3 turns of history
add("L8_chunk", "L0_control", action_format="chunk", max_chunk=4)  # up to 4 deltas per call, one MOVE line each
add("L9_no_feedback", "L0_control", done_hint=False, recover_from_thinking=False)  # environment step only
add("L10_bare", "L0_control", prompt="bare", agent_size=None, cameras=["agentview"], proprio=False, window=3,
    action_format="chunk", max_chunk=4, done_hint=False, recover_from_thinking=False, effort=0.1)
# diagnosis: what carries the skills probe (v36, 45% held-out)? the same macros, targets with and without the depth map
add("S0_skills_depth", "v36_final_eff05", mark=False)              # v36 without MARK (MARK reads the depth map)
add("S1_skills_ray", "S0_skills_depth", action_format="skills_ray")  # pixel + height ray, camera calibration only
add("S2_skills_abs", "S0_skills_depth", action_format="skills_abs")  # base-frame x y z, no camera geometry at all
add("S3_skills_abs_native", "S2_skills_abs", **{**NATIVE, "action_format": "skills_abs"})  # and only native observations
# failure analysis (2026-12-15): native misses close in the air above the object; give the table height (and px/cm)
add("L11_table_height", "L0_control", scale=True)

# oracle control (2026-12-16): the simulator's object positions as text every turn; separates "cannot perceive" from "cannot act"
add("O1_oracle_objects", "L0_control", oracle_objects=True)
add("O2_oracle_first", "L0_control", oracle_objects="first")   # positions once, in the first observation
add("O3_self_localize", "L0_control", oracle_objects="self")   # the model's own direct estimate, first observation (needs the localize LoRA)
add("O4_oracle_extent", "O2_oracle_first", oracle_extent=True)  # plus each object's bounding box (size and span), first observation
add("O5_oracle_extent_abs", "O4_oracle_extent", action_format="abs_json")  # the interface once positions are known: absolute targets
add("O6_oracle_noise2", "O2_oracle_first", oracle_noise=2.0)   # how accurate must localization be? Gaussian noise per coordinate, cm
add("O7_oracle_noise5", "O2_oracle_first", oracle_noise=5.0)
add("O8_oracle_names", "L0_control", oracle_objects="names")   # object names only, first observation: separates knowing what from knowing where

# test-time self-pretraining, step 0 (2026-12-17): explore a scene with no task, write notes, use the notes in context
EXPLORE = ("There is no assigned task in this episode. Explore the scene to learn where things are and how they behave, so "
           "that later you can do any task in this scene quickly. Set yourself small goals, one at a time, and try them: for "
           "example, move the tool point onto an object to learn its position, grasp an object and lift it, set it down on "
           "something, open a drawer or turn a knob. When a goal works or fails, pick a different one; do not repeat a goal "
           "you already did. Start each reply's answer with a line 'Goal: ...' naming your current goal, then the action. "
           "The episode ends by itself after a fixed number of motor steps; until then, keep exploring.")
WRITE_NOTES = ("The exploration is over. Write notes about this scene for yourself. Later you will be put in this same scene "
               "with a task you do not know yet (objects may be shifted by a few cm), and these notes are all you will "
               "remember. Write facts you actually observed, not guesses: each object you identified and where it is, as "
               "tool-point coordinates in cm, taken from where the tool point actually was when the gripper touched, "
               "reached or held it (say which), the table height and object heights, which grasps worked or failed and "
               "why (height, opening, approach), how moves showed up in the two cameras, and mistakes to avoid. If you "
               "already had notes, rewrite them as one complete updated version. Plain text, at most about 600 words, "
               "no action.")
add("T0_explore", "L0_control", instruction_override=EXPLORE, write_notes=WRITE_NOTES, done_hint=False, reserve=12000)
add("T1_self_notes", "L0_control", notes_file="notes.json")   # the notes T0 wrote, first observation only
