Goal: none (exploration ended). Notes below.

Updated notes on the tabletop scene (observed this run)

Layout / coordinates (robot base at back; +x forward/away, +y robot's left, +z up):
- Open white drawer on the left of the table (+y side): flat light-wood front with three dark horizontal handles stacked vertically; pulled out partway. Tool moved to (68.5, 3.2, 21.7) and stopped ("stopped") — arm touched the drawer/cabinetry area. Approach the drawer side slowly, do not push the tool far +y.
- Patterned metal/foil bowl with a thin yellow/gold rim (leafy swirl design), ~8-9 cm across, ~3-4 cm tall, sitting slightly right of image center (image ~0.56, 0.64) in agentview. In agentview it is below the bottle; in wrist view it appears upper-middle/left when the tool is at (66.7,-5.5). Tool reached it at (66.7,-5.6); grasp failed twice.
- Orange ketchup bottle (silver/gray cap, "Ketchup" label, yellow band), ~12-14 cm tall, mid-body radius ~2-2.5 cm. Sat upright at (63.5,-8.5), just behind the bowl toward -y (right side from robot). Confirmed graspable: fingers at mid-body height, closed, lifted cleanly to z=20.7, and it carried while moving.
- White plate with double red rim stripes, ~10-11 cm across, on the right of the table (-y side) at roughly (63.6,-20) to (63.6,-23.4). It stays flat on the table.
- Table: light oak, ~0-4 cm thick. Backsplash dark; no other movable props found.

Successful grasp (observed):
- Bottle: at z=6.8, open ~7.9 cm wide, fingers centered over mid-body, close -> 0.4 cm, lift to 14.8, then 20.7: width stays ~0.1-0.2 cm and the bottle dangles from the fingers (label visible in wrist image below the fingertips). Carried it while translating toward the plate (y -8.5 -> -27.4) without dropping it.

Failed grasps (observed):
- Bowl rim: approached from above with fingers open, lowered to z=5.7/4.7 (fingertips at ~rim height, bowl centered-ish in wrist view, fingers spanning the rim), closed to 0.2-0.6 cm. Lifting did not pick the bowl up; it stayed on the table. Repeated once and failed the same way. The rim grasp does not work in this scene; also note the close sometimes shifted the bowl slightly in frame but not into the grip.

Camera / motion mapping (verified):
- Agentview: robot base top, +x toward image bottom, +y toward image left. Wrist world → image: +x toward image top, +y toward image right, fingertips at bottom edge.
- Moving the camera +y (robot-left) shifts world content toward image-left (verified with bowl). Moving camera -y (robot-right) shifts content image-right. Moving camera +x (forward) shifts content slightly image-down. To bring an object under the fingertips: move the tool so the object drifts toward the wrist image center (image y ~0.5, image x ~0.5); do not chase the agentview.
- yaw 0.02 rad was harmless; avoid yaw drift above ~0.2 (per earlier notes).

Mistakes to avoid:
- Do not try to grasp the bowl rim; use the bottle path instead.
- Descending while the bowl is in front (+x) of the feedpoint can put fingertips on the bottle; center the target in the wrist image before closing.
- Do not push the tool far +y (drawer side); if a move ends "stopped", retreat straight up, then translate laterally.
- Closing then lifting is fine once alignment is confirmed; don't re-close over the same target repeatedly — lift, re-center, retry.
- When lifting an object that is lying loose (bottle held below fingers), carry it at 15-20 cm and lower slowly when parking it.

Last tool state: (63.6,-23.4,16.8), yaw 0.02, gripper closed 0.1 cm holding the ketchup bottle, near the plate on the -y (right) side.