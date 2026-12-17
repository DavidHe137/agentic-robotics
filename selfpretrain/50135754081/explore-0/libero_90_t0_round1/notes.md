Scene notes (observed, this session, no assigned task)

Layout (robot base frame, cm; +x forward/away, +y robot-left, +z up; tabletop z=0 reference):
- Open dark-brown wood drawer on robot-right side (image right in agentview = -y robot side). Drawer top surface/ridge ~z=15-16 (collision observed at tool z≈15.3-15.4). A VERTICAL-ish gray handle bar with two horizontal mounting nubs protrudes toward the robot at robot x≈62, y≈-4.5, spanning z≈8-20. Handle runs along the robot's +x direction (in the wrist view it runs image-vertical).
- Silver-patterned bowl with glitter/sand, diameter ~9-10 cm, centered robot x≈56-57, y≈+0.5, rim height ~4-5 cm. Too wide for the 8 cm gripper; rim grasp failed every time (bowl stayed on the table; never held). Fingertips straddle the bowl edge when the tool is over the pudding column — descending into that column always stops at z≈15.3-15.4 (something in the path: likely the bowl rim/drawer ridge; NOT the box — the box is only ~4 cm tall).
- "Chocolate Pudding" box (brown/red, cow image, ~5-6 cm wide, ~4 cm tall): robot x≈62-64, y≈+2.5-3.4. Never successfully grasped (blocked during descent). Confirmed tool over it at z=26.7-27 (wrist view: center-top). Pudding sits in front of (away from robot from) the bowl? Actually: pudding is ~8 cm +x and ~2 cm +y relative to the bowl center; bowl is nearer the robot.
- Two "Butter Farm Farm Fresh" boxes (red/orange with cow image, ~5-6 cm wide, ~4 cm tall): stacked along robot x, near box x≈58-60, far box x≈63-64, both at robot y≈+13 to +13.5. Grasps failed TWICE: fingers around a box (e.g., center tool y=+15.1, z=4.0, close → 0.4 → lift 10 cm → 0.2, box still on the table; agentview/wrist confirm both boxes remain on the table). The two boxes are so close together (shared y-column, ~5-6 cm apart in x) that centering the fingers on one is hard.
- Table area otherwise clean, light wood, tabletop spans full image, cabinets dark green in background, stove top behind robot base.

Gripper: open reads 7.6-8.0 cm wide; "close" drives to 0.2-0.4 cm (clamped reads 0.1-0.2); clamping the handle bar reads 1.3 cm at closure. Fingers' opening axis: along robot +y direction; fingertips sit slightly ahead of the tool point (+x); fingers' tips run along the bottom edge of the wrist image.

Grasps that WORKED: drawer handle — approach over handle (tool x≈62.3-62.4, y≈-4.5, z=22.7), descend only ~1 cm to z=21.7 (stops: don't descend deeper — you'll hit the handle top/bar), close gripper (1.3 cm), then pull toward robot (-x) 6 cm → drawer came along; push +x 10 cm → drawer returned in. Took ~3 moves. After release (open gripper, back off -x/+y ~10, z 22→27), tool at x=60.7, y=5.2, z=27.0.

Grasps that FAILED: bowl rim (too wide), pudding box (blocked at z≈15.3 in its column — bowl+drawer region occupy the descent path; tool cannot reach the box before something stops), both butter boxes (box slips through fingers on lift; never held).

Cameras:
- agentview: front, robot base at top of image; +x toward bottom of image, +y toward image left, +z up (foreshortened). Table dominates lower half; drawer at right edge; bowl center; butter boxes lower-left (robot +y); pudding bottom-center.
- wrist: gripper-mounted, looks down past fingers; yaw 0 → +x toward top of image, +y toward image right; black finger pads along bottom edge; table spot straight below fingertips sits just above center when high, drifts toward the bottom edge as the tool descends; open-fingers gap spans the bottom-center.
- Both cameras confirm "tool position": in the wrist view, the tool point is ~1/3 from the bottom (center-ish).

Move/approach behavior:
- Long moves are expensive (~20 cm ≈ two 3 cm moves); combine gripper changes with moves; avoid moves you must undo (e.g., drifting gripper through empty space wastes budget).
- Descent works fine over the butter boxes (reach z=4.8-6.5) but stops at z≈15.3-15.4 when over the pudding/bowl column.
- After "stopped (arm touched something)", go up ~2 cm and correct the approach (e.g., move to an alternate column) rather than forcing down.
- Wrist-image object positions: pudding = top-center-left; bowl = lower-left/center; two butter boxes = right side, stacked (near box lower, far box upper). Drawer handle = left edge (image left = -y).
- Gripper "open" = read ~7.7-8.0 cm; always re-check width after close; wrist view confirms what is being clamped.
- Mistakes to avoid: don't target the bowl (too wide); don't descend into the pudding/bowl column (stops at z≈15.3-15.4; the whole area between the bowl, pudding, and drawer is cramped — never reach the pudding box this way); don't trust butter-box grasps (box slips on lift); don't over-descend toward the drawer handle (stops at z≈21.7 by design — close there). Yaw changes of -0.02 to -0.05 rad occur on long moves without commanding them.