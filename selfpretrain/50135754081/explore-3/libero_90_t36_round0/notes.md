Notes (scene: Franka Panda tabletop)

Layout (base frame, +x forward away from robot, +y robot left, +z up):
- Table: light-wood textured top, occupies foreground (image lower half). Plate and microwave on it.
- White plate with red concentric rings, ~1 cm thick, sits at about x=57.8, y=-2 (tool was at x=55.7/57.8, y=-2.2/-2.5 when it was centered-ish). In wrist view it appears as a red-ringed disc in front of (above) the fingers.
- Black microwave at the image-right / robot's right (-y) side: body roughly x=55-75, y=-10 to -25, ~30 cm tall. White/gray bowl (~10 cm wide, shallow) sits on its top, roughly x=62, y=-12.
- Microwave door has a gray vertical handle protruding toward the robot (+y side) over the table edge, roughly x=65, y=-8, z from ~10 to ~28. It physically blocks straight-forward/down approach to the plate and bowl — moves stopped when z was low and tool passed x≈63-65/y≈-2.
- Background: dark green cabinets, black drawers with horizontal handles (left image edge and right), black speckled countertop, stove top.

Cameras: agentview (front): plate near bottom center, microwave at image right (-y), robot at top. Wrist camera (looking down past fingers): +x toward top of wrist image; fingers at bottom edge; anything between fingers appears at bottom edge. Microwave/handle shows on wrist left edge (-y). Objects in wrist image upper half are in front (+x) of the tool point.

Grasps tried:
- Plate: lowered to z≈2.9-4.4, closed to ~0.2-0.4 cm wide — no pickup; plate stayed on table both times (wrist showed fingers closed at plate's near edge but plate not held). Handle blocked low approach repeatedly; raised to z≈11-14 / y shifted +2 then descended to 4.4, still failed. Plate rim grasp unreliable — don't keep retrying it the same way.
- Microwave door handle: SUCCESS. Tool x=65.0, y=-10.5, z=24.8; opened width 7.9, closed to 0.1, pulled toward robot (-x, 12 cm). Wrist then showed handle protruding horizontally out and agentview/wrist showed the door opened. Gripper width after this: 0.1. Opening and retreating with gripper open 7.6 cm, z→34.7.
- Bowl on microwave top: never successfully grasped — approach stopped by handle/microwave (tool hit at x=66.9, y=-7.6, z=30.8 with closed, 0.1-wide gripper). Don't retry from the plate side; needs approach from the bowl side (+y/right of microwave is blocked by microwave body; needs to come from above/ahead of microwave).

Mistakes to avoid:
- Don't path through the microwave handle (sticks out over table at y≈-8): moving forward at z<12 or down at y≈-2 runs into it. Raise z to ~10+, shift y toward +2, then descend only over plate center.
- A closed gripper (0.1-0.4 cm wide) does NOT mean an object is held — verify with wrist image (object should be between/above the fingers at bottom edge) and check lift. Plate closed with 0.2 cm and did not lift.
- Agentview and wrist disagree on "is it grasped": trust wrist for fingertip contact and agentview for pose.

Tool range / motion: moves of 8-12 cm in x/y/z completed fine at z 25-43; some moves "stopped" (arm touched something) or "timeout" (mid-motion), leaving tool partial. Long moves not always reached — small chunks safer.