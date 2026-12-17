Scene exploration notes (Franka Panda, tabletop kit, yaw≈0) — updated from this session:

Layout (base/robot frame, tool-point coords where observed):
- Hot sauce/ketchup bottle (orange-red body, gray cap, "Tomato Ketchup"-style label): approx x≈60, y≈-2. Observed with gripper at x=60.3,y=-1.9 z=24.9. Height ~10-11 cm; fingertips stopped at z≈13.1-15.5 while descending (collision with cap/neck region), and at z≈8.8-9.1 around the body. Never successfully grasped (see below). Bottle sits visually below the bowl in agentview (larger... actually bottle is above the bowl in agentview, at smaller x).
- Crinkled-foil/metal bowl (yellow rim, crumpled-foil interior): approx x≈60, y≈-4 to -5.5. Observed tool at x=58.9, y=-5.2 above it. Rim ~5-6 cm high; descents in earlier/this session stopped mid-move. Never successfully grasped.
- White plate with red/pink concentric rings: approx x≈69-71, y≈-16.5 to -17.7 (right edge of agentview ≈ smaller y). Observed tool at x=69.3, y=-16.7 with plate nearly under fingertips. Shallow, ~1-2 cm tall rim. Never successfully grasped.
- Open drawer: LEFT side of agentview (large +y), approx x≈42-53, y≈14-22, black side panels, white wood-grain front, gray cylindrical vertical-post handle with horizontal bar. Drawer front spans the left third of agentview. Cabinet with dark olive/gray drawers and black bar handles sits at back; black speckled stovetop at very back.
- Cabinet base at top of agentview; +y toward image LEFT in agentview. Drawer front at bottom-left (close to viewer, large y) with handle bar extending outward.

Table/heights: table is z=0 (objects rest on it). Bottle ~10-11 cm tall (cap ≈ z 11-13). Bowl rim ≈ 5-6 cm. Plate rim ≈ 1-2 cm. Tool reset was x≈45.5 y≈0.2 z≈26.6 yaw≈0.

Frames/cameras:
- agentview: static front; base at top, +x toward bottom of image, +y toward image LEFT, +z up (foreshortened).
- wrist: camera on gripper looking down past fingers; yaw=0 → +x toward top of wrist image, +y toward image right; black finger pads at bottom edge; spot below fingertips slightly below image center when high, moving toward the bottom edge as gripper lowers.

Move/grasp behavior (observed):
- Gripper opens to ~7.6-8.0 cm, closes to ~0.1-0.4 cm (a fully-closed reading of ~0 cm means something is not being held; "partly closed" ≈ 0.4 cm indicates fingers pinched something or hit near it).
- Many descents reported "stopped" (z clamped ~4.7-9 over plate/bowl area, ~13-15.5 over the bottle). "Stopped" = arm touched something: retreat up a few cm, re-center, retry once — do not repeat the same grasp unchanged.
- In wrist image, an object in FRONT of the fingertips (image center, above the pads) will never be captured by closing. Fix: move tool toward the object (+x) so the object shifts DOWN in the wrist image toward the finger pads, then descend, close, lift. This is how the plate/bottle alignments were corrected.
- Bottle grasp: attempted at cap (closed at z≈13.9, width→1.6, lift→dropped) then at body (closed at z≈9.1, width→0.4, lift→dropped). Bottle stayed put both times. Treat bottle grasp as unreliable/failed.
- Plate grasp: descended to z≈4.7 and z≈6.3 with the rim near/under the left finger; closing gave width 0.4 and the plate stayed flat on the table both times. Consistently failing because the rim sits between/under only one finger, not centered.
- Drawer: closed gripper on the drawer front edge at tool x=53.5,y=22.4,z=23 — both +x pull and -x push stopped within a few cm (z stayed ~23, gripper stayed 0.1). Drawer front did not move; likely either fingers on the wrong part (front edge rather than the gray handle) or drawer jammed. Drawer handle (gray cylinder) is near image x≈0.40,y≈0.47 in agentview.
- All three grasps (bottle, bowl, plate) failed by the end; the open drawer could not be pushed/pulled.

Mistakes to avoid:
- Don't close the gripper while the target appears above-center / in front of the fingertips in the wrist image; re-center with +x (forward) moves first so the target drops to the finger line.
- Don't re-attempt the same grasp after it fails; retreat up, re-center, pick a different approach or a different object.
- Long moves (10-30 cm) are fine when far; use 1-3 cm moves only for final alignment.
- When a move ends "stopped", rise a few cm and correct before pushing again.
- The bowl, plate, and bottle all sit in the right/center-right half of the table (x≈59-71, y≈-16 to -2); the drawer is on the large-+y (left-in-agentview) side (x≈42-53, y≈14-22).