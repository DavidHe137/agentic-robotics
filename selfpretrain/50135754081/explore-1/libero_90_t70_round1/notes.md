Scene notes (tabletop simulator, Franka Panda + parallel gripper, yaw≈0, open width ~7.8cm, fully-closed ~0.2-0.4cm):

Objects (best-observed positions):
- Plate: red/white concentric-ring plate, large (~14cm diameter, low rim). Front (+x) area: at tool x=61.5/y=-1.6 it fills the wrist view; in agentview it is bottom-center. World position approx x=61.5, y=-1.5.
- Red patterned mug (red with white floral pattern, red handle): sits behind/under the arm carriage, near center (+y side). In agentview (z=20.5) it appears directly below the carriage; at low z it is fully occluded by the robot body in both views. Tried tool x=44-47.8, y=2.0, z=5-8.6: close gave 0.4cm wide (empty) each time. Never grasped.
- White dimpled mug: standing cylinder with handle, image-right of carriage in agentview (-y side). z=3-4.1, x=47.5-51.1, y=-5.5: close gave 0.4cm wide (empty) repeatedly; x move to 51.1/51.2 "stopped" (arm touched something). Wrist view NEVER shows it (empty table, only plate in a corner). Never grasped.
- Chocolate box (slender pack, ~3cm tall, "Pudding" text visible in wrist view): image-left of carriage in agentview (+y side). In wrist view at tool y=+5.0 it appears at the right edge (wrist +y = right). At tool x=47.8, y=7.6, z=5.2 the arm "stopped" (touched something), close gave 1.1cm wide; lifting to z=15.1 gave 0.2cm with the box still on the table (agentview shows it down at bottom-left). Grasp FAILED.
- Table: brown wood, z=0. Heights: mugs ~11-12cm tall; chocolate ~3cm; plate low (1-2cm rim).

Cameras:
- agentview: robot base at top; +x toward bottom, +y toward image-left. Chocolate appears image-left-bottom, white mug image-right (around carriage depth), red mug below carriage (only when high), plate bottom-center.
- wrist: looks down past fingers; +x toward top, +y toward right. At low z, the table spot below the fingertips is at the bottom edge (mostly hidden by the dark gripper block). High z: spot is just below center. Plate appears at top (front) corner. Chocolate visible at right edge when tool is near it. Red and white mugs never appear in the wrist view (hidden directly under/behind the gripper block or out of frustum).

Moves/grasps:
- "stopped" = arm touched something (chocolate approach, white-mug x approach): raise a few cm and correct.
- All grasp attempts failed: red mug (0.4 empty, multiple z/x), white mug (0.4 empty at z=3.1-4.1, x=42-51.2, y=-5.5 to -9.5), chocolate (1.1cm partial, stayed on table). Plate was never attempted in this session.
- Gripper closed at 0.2-0.4cm = empty; 1.1cm = partial contact (likely the chocolate) but the object did not lift.

Mistakes to avoid:
- Don't trust tool point as object position; several objects sit off-axis behind the arm body — check wrist view (and accept it may not show the object) and agentview carefully.
- Don't close above an object; go to mid-body height (~3-5cm) and close.
- Chocolate grasp: closing on the box while the arm is already near the stop limit can leave the box behind — retry from above at the correct rim/center, or grasp from the front.
- Watch screen depth: in agentview, image-left = +y, image-right = -y, lower on image = more front (+x). The chocolate's world position is at x≈47.7, y≈+5; the white mug's true position could not be localized by direct wrist view.