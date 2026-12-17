Scene notes (observed this session)

Coordinate frames:
- State positions: tool point (between fingertips) in robot base frame, cm: +x forward (away from robot), +y robot's left, +z up. Table at z=0.
- Agent view: robot base at top of image; +x toward bottom, +y toward image left.
- Wrist camera (on gripper, looking down): +x toward top of image, +y toward image right, fingers at bottom edge; spot straight below fingertips is near bottom edge when gripper is low (occluded by finger pads), nearer image center when high. In the wrist image, a fixed object appears at image position ≈ (object_y − tool_y, object_x − tool_x); to center an object, move the tool point toward that object by the offset in that axis. Important: a low descent over an object shows the object at the top of the wrist image (in front of fingers), not between the fingers — do not mistake that for being on top of it.

Objects (approximate, as observed/touched):
- Gray stove plate with round spiral coil: image-left, robot +y side (image left). Descent stopped against its edge around tool x≈67–69, y≈+8.
- Black stove knob: behind the stove plate, also robot +y side, roughly x≈65–67, y≈+9–10, black round base with upright handle. Never successfully grasped.
- Moka pot (white, octagonal body ~5–6cm wide, black knob on lid, black handle): center-right of table, robot frame roughly x≈72, y≈+4 (wrist image: right of finger line, ahead). Height ~13cm including lid; lid top ≈ z≈12.5–13. It tipped over diagonally onto/toward the stove plate during a collision with a combined move.
- Frying pan (dark interior, wide ~20cm, black handle extending toward robot/-y side): image-right, robot frame roughly x≈72–73, y≈−9 to −10 (near tool's current position). Rim height ~4–5cm; pan is wide compared with the 8cm finger spread, so the fingers span its interior, not its edge.

Grasps:
- Moka pot: failed twice. Approaching from above (fingers at lid level z≈12.9–13) the lid blocked descent; at body height (z≈6.9) the fingers landed beside the pot (pot appeared at top/front of wrist image, occluded between fingers at bottom), close → 0.4cm wide, nothing gripped. A crash combined move pushed the pot toward the stove edge and tipped it. Lesson: to grasp this, fingers must reach body height while being beside the lid — hard from above; approach along x and lower beside the lid, or accept failure.
- Pan: approach at z≈14 over center, descend stopped at z≈8.4 on the rim/interior. Open at the rim after descending (z≈8.4) and closing → width 0.4, nothing gripped (fingers were above the empty interior, not on an edge). Handle grasping never attempted.
- Stove knob: not attempted to closure yet; tool reached toward it but a combined move touched the moka pot and stopped.
- Generic: "close" on empty space gives 0.4cm width and no image change; any grasp that ends 0.4cm wide means nothing is between the fingers — open, lift, re-center, retry.

Moves & camera tells:
- Long moves (10–30cm) fine. Combined moves stop mid-way if the path would intersect an object; go up a few cm and re-approach.
- Descents "stopped" → arm hit something; lift and correct rather than forcing down.
- Agent view x-position of an object correlates with image y (bigger image-y = bigger x, toward bottom); wrist view left/right tracks robot-left/right (+y robot-left = agent image left = wrist image right).
- Yaw is near 0 everywhere; no yaw-change exploration done.
- Avoid: combined approach-then-descend moves over obstacles (knocked the moka pot over), and trusting wrist-image "centered" when the object is in front of the fingers rather than between them (object appears at top of wrist image).

Scene state at end of session (note: moka pot tipped onto/toward stove edge, pan and stove unchanged).