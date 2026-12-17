Scene notes — Franka Panda, tabletop simulator (updated after this session).

Frames: robot base at top/back of agentview; +x forward (away from base, toward bottom of agentview); +y toward image-left of agentview (robot's left). Wrist camera: +x toward TOP of wrist image, +y toward wrist RIGHT. Camera yaw ≈ 0 (episode start yaw=0: tool x=46.0 y=-0.6 z=26.9). Height (+z) = up.

Objects:
- Patterned bowl: silver/black mandala-printed metal with yellow rim stripe, black curved bottom. Center ≈ x≈56, y≈2 to 3, radius ≈6.5–7 cm, height ≈6 cm, table at z≈0. It sits center of the table, left of the drawer, right of the plate.
- Plate: white with red concentric rings, ~11–12 cm diameter, ~1 cm thick. Center ≈ x≈55–58, y≈15–20 (image-left/below of bowl; +y of bowl in wrist view — remember +y toward agentview-left). Never successfully pinched (earlier session, rim grasp did not carry it).
- Black mini-cabinet drawer (right side, image-right = -y side): spans roughly x≈48–52, y≈-12 to -19. Three grey cylindrical handle pulls stacked vertically on its robot-side (image-left) edge, protruding toward +y (robot side). Handles ~2–3 cm long.
- Background cabinetry (not interacted): grey drawers left, olive/khaki drawers right with black bar handles, black countertop with stovetop burners.

Behavior confirmed this session:
- Bowl: narrow/wide-rim grasp never carries. Fingers closing over the bowl interior (fingertips inside ~±4 cm of the tool point) close to 0.1–0.4 cm with nothing in between, and a sideways push did not move it (bowl is heavy/stable). Rim pinch attempts fail because bowl (13–14 cm dia, 8 cm gripper) puts both fingertips INSIDE the footprint. Do not retry the same pattern.
- Plate: rim-pinch also fails earlier (0.4 cm close, lift did not carry it). Wrist bottom edge is NOT a reliable carriage cue — verify in agentview.
- Drawer handle: at tool y≈-13 to -13.6, fingers closed 0.4–0.1 cm, no handle between fingers (wrist shows handle at top-left edge, barely clipped), agentview never showed it taken, and pulling in +y did nothing. Handles appear outside the ±4 cm finger spread even when vertically aligned (z 3.9–6.4) — the handle likely sits slightly -y/+x of the fingertip plane, or the cylinder orientation doesn't permit a pinch. Treat the drawer/handle as not grabbable with this approach; do not repeat.
- Fixes/readings: "reached" = move completed within limits; "stopped (the arm touched something)" = near an object — go up a few cm and correct. Open gripper ≈ 7.6–8.0 cm wide; closed reads 0.1–0.4 cm.
- Wrist-view offsets: object appears at image-top (+x) when the tool is behind it, image-bottom when the tool is at/past it. Tool z≈6.4 with bowl present fills the upper 2/3 of wrist view. Agentview shows object motion authoritatively.

Moves: long moves 10–30 cm in one action; 1–3 cm only for final alignment. Arm over the bowl at z≈14–15, z≈6.4 just above the rim; bowl rim roughly at z≈5.5–6.5.

Mistakes to avoid: don't redo rim/center pinches of the bowl or plate (they don't carry); don't re-pinch the drawer handles with the same approach (unproductive); after "stopped" don't ram — lift 1–3 cm and re-aim; check agentview before declaring a lift successful; the plate/bowl are stable but NOT graspable with this gripper — for tasks needing them, consider slide/push moves instead of lifting.