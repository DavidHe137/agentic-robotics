Scene notes (Franka Panda + parallel gripper, tabletop simulator)

Layout (agentview: +x points toward bottom of image, +y toward image left; wrist camera: +x top of image, +y image right, fingers at bottom edge):
- Wood-grain table; back-left gray cabinets, back-right dark-green drawers with horizontal black handles; dark-brown drawer unit on the image-right (robot's right, -y) with three vertical peg handles on its front face.
- Objects on table (approx, tool-point coords from exploration):
  - Small metal patterned bowl, back: tool was at x=47.3 y=2.8 z=5.1 over it; ~1.5-2 cm radius rim height ~4 cm. At hover x=44.9 y=0.2 it appears top-left in agentview (toward bottom of image from tool = +x? actually back of table = smaller +x? Careful: agentview +x toward bottom of image, so back-of-table objects appear higher in the image = smaller x).
  - Two larger identical metal bowls at front-left, appearing lower in the agentview (larger x, smaller y), roughly around x=42-43, y=+2..+4 region; diameter ~7-8 cm, rim height ~3-4 cm. One wrist-view large bowl sat center-right at tool (44.9,-5.1) and another at (42.9,3.6)/(47.3,2.8).
  - Flat red-rimmed white plate (~9-10 cm diameter) center-left, in wrist view appears top of image near tool, roughly x=43-46, y=+2..+4.
  - Dark-brown drawer unit at image-right (-y, robot right), extends toward the robot (+x) edge; top at z~14.9; handles are竖直 (vertical) gray pegs on the drawer front face around z 9-12, at tool x~46-49 near the front face.

Gripper behavior: open ~8 cm wide (7.6-8.0); closing closes all the way (0.2-0.4 cm). Grasp attempts (closing with fingers over the object) always read "partly closed" (~0.4 cm) and the object did NOT move — the bowls/plate are wider than the finger span, or the fingers pinch inside the rim rather than wrapping it; the gripper never successfully held anything (width went to 0.2 with no lift). There is no single grasp recipe that worked from above for bowls/plate.

Drawer exploration: approaching from above at x=48.4 z=10, closing on the peg and pulling (-x) did not open the drawer; the peg sits in front of/left of the finger plane. Moving +x over the drawer stopped ("arm touched something") around x=49.4-49.5 z=9-10, and descending stopped around z=14.9 over the drawer top — the drawer top blocks descent. Backing off in -x then descending in front (x~41.6, z=10) let the tool sit clear, then +x to x=48.4 z=10 put the peg visible at top of wrist image (slightly left of center), but fingers at z=10 with peg ~1-2 cm forward still didn't pinch it. Approaching with wrist yaw adjusted wasn't tried.

Heights: table is the reference plane (z=0); tool z hovered 5-25 cm. Bowl rim heights roughly 3-4 cm. Drawer top ~14.9 cm.

How moves showed up: agentview is good for coarse position (+x toward viewer/bottom); wrist view gives fine centering (object at image center = under fingertips, spot directly below fingertips). Moving tool +x made a far plate appear smaller at the top of the wrist view rather than moving toward it — judging by the wrist image alone can be misleading when approaching forward; use agentview for coarse placement, wrist for fine alignment.

Mistakes to avoid: don't assume closing at rim height grabs bowls/plates (it doesn't); don't push +x blindly over the drawer (arm stops on the drawer top); don't repeat the same rim-close grasp more than once (it fails identically); don't expect the drawer peg to be graspable from above — approach from the front side of the drawer instead. Safe hover position: x=44.9 y=0.2 z=25.0, gripper open ~7.8.