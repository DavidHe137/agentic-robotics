Scene notes (exploration, kitchen-table simulator, Franka Panda + 8cm parallel gripper):

World: base at back (+y is robot's left / image-left in agentview), +x forward (toward viewer/bottom of agentview), +z up. Camera: agentview fixed front; base + cabinets at top of image, table fills lower 2/3. Wrist camera: +x = top of wrist image, +y = image right; black finger pads at bottom edge; spot below fingertips sits slightly below image center when high, near bottom edge when low. Spot alignment needs nudges in +x and ±y jointly.

Objects (world coords, from where the tool got closest):
- Bottle (dark green, cork cap, ~13cm tall): around (46, 2, 0-13). Bottle neck/cork appears in wrist image at top-center/left; bottle body ~4cm wide.
- Patterned bowl (white/black swirl, thin gold rim, ~17cm diameter): center-ish of table, around (55, -4, 0-5) — in agentview it sits just right of the bottle, lower half of image.
- Open drawer (left cabinet side, world +y/image-left): white slatted front, dark vertical handle near its right-center edge (toward world -y), pulled out toward +x (toward viewer). Drawer interior visible; front face roughly z 2-10, handle protrudes +x.
- Wooden planks (right side, world -y/image-right): 2-3 stacked/tilted oak planks (light wood) on a dark reddish-brown slatted mat, around (68-70, -8 to -15, 0-12). Planks are angled; upper plank tilts up toward the robot. Arm gets "stopped" when approaching from the front/robot side; lower/narrow contact region near (59, -14, 21) is the edge of the stack. Not 4-5 cm thin planks; grasping them failed.
- Other: white/gray block at left near drawer; back cabinets with handles left/right.

Grasps/approaches:
- Drawer handle — WORKED (earlier, per prior notes): pinch the vertical handle, close to ~0.6cm, pull +x. Drawer moves along +x.
- Bottle — FAILED twice earlier at neck (z≈6.8) and body (z≈5.8); closed gripper stayed 0.2-0.4cm but bottle never lifted. Tried the neck from above at z≈14 in this session (gripper to 0.2-0.4cm) but did not actually hook the neck; closed gripper in mid-air and pushed with no result. Do NOT re-pinch the neck/body the same way — likely can't lift with a thin pinch.
- Bowl rim — FAILED earlier (pinch rim from top, closed 0.4cm, bowl stayed). 8-cm parallel gripper can't span the 17-cm rim; no handle.
- Planks — FAILED: arm "stopped" repeatedly when moving toward them, even at z=20, because the tilted top plank reaches toward the robot. Approach only from the front/low side or side-on would be needed, and still untried successfully.
- Pushing the drawer front — attempted: close gripper on the back of the drawer face, push -x. Reached without stopping but did not clearly close it (drawer front still protrudes; wrist image showed the face near the top edge). Pushing while fingers lie behind the ribbed face didn't produce a visible gap change.
- Pushing the bottle sideways — attempted (close on neck region, push +y); bottle did not visibly move (gripper closed in mid-air near neck). Don't push bottle sideways from above/neck.

Mistakes/avoid:
- Re-pinching failed targets the same way wastes motor-time. Switch targets.
- "Stopped" (arm touched something) means: lift 3-6cm first, then move sideways, then re-approach.
- The wrist image is more reliable for fingers alignment; agentview shows layout/height but foreshortens.
- Don't approach planks head-on from above; they're tall/angled and block the arm at mid-z.
- Low-z close over a thin object: the fingers extend below the tool point (fingers from tool point down to table or object); a tool point at z=14 means fingers reach ~9cm, i.e., neck zone, not body.

Current state: gripper open ~7.8cm; tool point ~(36.8, 0.5, 23.2); bottle at ~(46,2), bowl at ~(55,-4), drawer pulled out on left (world +y), planks on right (world -y), red mat under planks.