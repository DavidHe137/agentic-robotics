Notes on the tabletop scene (as observed):

Layout (robot base at back of table; +x forward/away, +y to robot's left = image-left):
- Open white drawer on the left of the table, with a flat front and three dark horizontal handles stacked vertically; the drawer is pulled out partway.
- Patterned metal/foil bowl with a thin yellow/gold rim (leafy swirl design), sitting slightly left of center (image-center-bottom). On the table it is low, ~3-4 cm tall; the bowl's brim is grippable from the rim.
- Orange bottle (ketchup-style) with silver cap, tipped over lying on its side next to the bowl, pointing Cap-left... actually cap to the lower-right in agentview; knocked over during exploration. Originally upright.
- White plate with red double-rim stripes on the right of the table.
- Table is oak-textured light wood; stove/backsplash behind, dark greenish cabinets on left and right.

Coordinates (tool-point reached/touched them):
- Started at (45.6, 0.3, 26.5), gripper open ~7.7-8 cm. Home-ish position (45.8, 0.0, 26.3).
- Bowl: appeared in agentview center-bottom (around image (0.56, 0.64)); bowl rim ~8-9 cm across. Tool point was driven to (60.0, -1.8, ~3.6) area where the gripper touched/stopped (fingers near bowl rim). Grasping failed: fingers closed to ~0.4 cm width but nothing got pinched — the bowl rim was in front of/offset from the fingers in the wrist view; closing did not capture the rim.
- Plate: right side (image (0.86, 0.63)); tool was driven to (61.9, -20.0, 7.4) etc.; close attempts also failed (fingers swung in front of plate; plate remains on table). Retreats stopped at z=13-15, y=-16 to -19 area without giving satisfying reach; the arm likely hits reach limits there.
- Drawer handle: reached to (61.9, 12.3, 17.0)-ish and (57.0, 9.2, ...) but drawer collision happened (arm stopped); didn't get a clean grasp of the handle or drawer front.

Cameras: agentview = fixed front view of robot and table, robot base at image top; wrist = on-gripper down-look, +x up-in-image, +y right-in-image; objects on table appear in wrist view below the fingers (table surface fills most of the view), orange bottle/bowl visible at top when tool approaches partially behind/above them, and the fixed camera and wrist camera disagree on relative x when yaw drifts (yaw had to be reset to ~0 for alignment).

Moves: Moves show up in agentview as robot arm swing and gripper shift; wrist view visibly changes as tool descends, fingertips shrink into the bottom edge when z is low.

Mistakes to avoid:
- Don't try to grasp the bowl/plate at very low z with fingers centered-but-offset; first align so the object center sits under the fingertips (wrist view shows that if object is centered below the image center), then descend slowly.
- Moving +x (forward) too aggressively knocks over bottles/bowls; move in small lateral steps and at safe height.
- Keep yaw ~0; yaw drifts to 0.12-0.22 and broke the alignment. Reset yaw to 0 before grasping.
- The arm bumps the table/drawer when descending on the drawer side; approach the drawer front slowly and close by pushing its front, not by closing fingers around the handle.
- Retreats started = large downward z; go straight up first, then translate.