Scene notes (Franka Panda + parallel gripper, tabletop simulator) — updated after this session's attempts

Layout / tool-point coordinates (cm):
- Wood-grain table (z=0 reference). Back-left gray cabinets, back-right dark-green drawers with horizontal black handles; image-right = robot -y = dark-brown drawer unit with THREE vertical gray peg handles on its front face (front face faces the viewer / +x).
- Three identical metal patterned bowls (rim ≈ 3.5–4 cm high, diameter ~7–9 cm): one smaller back-center bowl around (x≈46–47, y≈+2..+4); two larger front-left bowls around (x≈42–44, y≈+2..+4 region) — wrist view keeps showing the front-right-ish large one near tool (48.9, 4.1) and one at (46.5, 4.9); the plate sits roughly (x≈46–47, y≈0).
- White plate with red rim (diameter ~9–10 cm, flat), roughly x=46–47, y≈0, front-center-left.
- Drawer unit on robot -y side, extends toward the viewer (+x) edge; top at z≈14.9 cm; the three vertical pegs sit on the front face around robot y≈-12..-14, z≈9–12 (peg cylinders span roughly z 9–13, with horizontal mounts protruding toward the viewer).

Gripper behavior: open ~7.7–8.0 cm wide; "close" closes to 0.2–0.4 cm and reads "partly closed"/"closed".

Grasps tried (all failed):
- Bowl rim grasp: descending to z≈4.9–5.2 with fingers centered over the bowl and closing fails — fingers pinch the inside of the rim, not the outside; lifting to z≈15–25 shows the bowl still on the table (no lift). Same for the plate — no successful grasp.
- Drawer-peg grasp: with yaw 0, tool at x≈48.5 y≈-9..-12 z≈10.7–13.2; the peg stays at the wrist-view left edge (not between the fingertips); closing fails. Rotating yaw = -90° so fingers point toward the drawer (image -y) and moving to y≈-13.8 z≈10.8 stops on contact ("arm touched something" when pushing -y/+x past ~x=50.1 y=-13.7); the peg still appears at the edge of the wrist view, so the grasp fails again. The drawer stays closed. Peg horizontal mounts protrude toward the viewer (+x), so approach from the front (+x side) at peg height, but the -y side is blocked by arm contact.
- Movement quirk: +x moves forward (toward viewer); in agentview +x is toward the bottom of the image, +y is toward the image left. In the wrist camera, +x is toward the top of the image and +y toward its right; an object appearing at the edge of the wrist image is NOT under the fingertips.

Mistakes to avoid: don't rim-close on bowls or the plate (always fails); don't push -y/+x hard into the drawer (arm stops); don't repeat the same rim-close grasp more than once; don't expect the pegs to be grabbable from above — the fingers must wrap around the vertical cylinder, which is hard at these distances.

Safe hover: x≈44.9–47, y≈0–1, z≈25–26, gripper open (~7.8), yaw≈0.