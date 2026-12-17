Scene exploration notes (Franka Panda, tabletop, one task at a time)

Layout (robot base frame, cm): robot base at top/back of agentview; +x forward (away from robot, toward bottom of agentview), +y to robot's left (image-left in agentview). agentview: robot base top, table fills lower half, cabinetry backdrop. Wrist camera: +x toward top of wrist image, +y toward its right; black finger pads always at bottom edge.

Objects observed:
- Patterned bowl: silver/black mandala-printed metal, yellow rim stripe, black curved bottom. Center sits at roughly x≈54, y≈-2 to -3, z near 0. Diameter ~13-14 cm, height ~5-6 cm. It is on the table center-right of the table.
- Plate: white with red concentric rings, thin/flat (~1 cm), diameter ~11-12 cm. Center near x≈62-65, y≈21-26, z near 0. Bottom-left of agentview.
- Black drawer/box (mini cabinet): dark brown/black box on the right side of the table (image-right, -y side), roughly x≈48-52, y≈-12 to -19. Its front face has three grey cylindrical handle pulls stacked vertically, protruding toward the left of the agentview (toward +y side / robot). Drawers on background cabinetry use black bar handles; not interacted with.
- Background: grey drawers left, olive/khaki drawers right, black countertop with stovetop burners; not interacted with.

Table: light-wood laminate top, flat, fills most of view; table edge visible at right. Gripper max open width ≈ 8 cm; closed reads 0-0.4 cm. Tracking: tool point at episode start was x=43.9 y=0.6 z=25.1.

Observed behaviors / failures:
- Bowl: closing gripper while "over" it never grasped it — wrist showed bowl center always forward (+x) of the fingertips and fingertips pinched air at the bowl's near rim. Lowering to z=1.9 stopped (touch) with gripper closed 0.1 cm, but the bowl stayed on the table; agentview and wrist both confirmed rim never pinched. Lesson: the bowl is large and shallow; rim-grasp attempt failed — do not repeat the same pattern; grasp by pinching rim closer to fingers or give up.
- Plate: approached across ~4 tries; final position had "stopped (touched)" with plate rim right between fingertips and wrist image showing near rim at bottom edge; close gave width 0.4, lift gave z=12, but agentview showed the plate still on the table (wrist image bottom edge alone is misleading — check agentview to confirm carriage). Same failure mode as bowl: rim pinch of a flat, large, thin item didn't work; repeated attempts wasted effort.
- Drawer: last state tool x=51.6 y=-12.2 z=6.1, fingers stopped touching handle region, gripper closed 0.4, drawer not yet opened (no pull attempted). Grey handles are ~2-3 cm long cylinders protruding horizontally; they'd likely open toward +y (image-left / robot-side-facing). Lesson: ensure fingertips reach the handle before closing; lift and check.

Camera/move guidance actually confirmed:
- agentview is authoritative for whether an object moved (watch whether it stays put). Wrist image is local but shows relative offset: object appears toward top (+x) when tool point is too far back; toward bottom edge when the tool point is at/past the object; if a move is "stopped", the arm hit something (near an object) — go back 1-3 cm and correct.
- The spot below the fingertips is near the bottom edge of the wrist image when the gripper is low. If the object fills the upper 2/3 of the wrist image, the tool point is already under/past the object; move +x a few cm to bring the object center toward bottom of wrist view.
- Wrist offsets: object at image-right = plate at +y; drawer at image-left... don't trust it without agentview.

Mistakes to avoid: don't re-do identical grasp sequences that already failed; use one lift-check after close; prefer grasping a small upright object (can/box/mug) when available; for rim/flat objects, place fingers at the near rim edge and close once, then verify with agentview before re-attempting.