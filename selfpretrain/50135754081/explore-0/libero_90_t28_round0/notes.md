**Scene exploration notes (Franka Panda, tabletop kit, yaw≈0):**

**Layout (base/robot frame, tool-point coords where observed):**
- Hot sauce/ketchup bottle (orange-red, gray cap, label): roughly x≈60-64, y≈-1.8. Height ~10+ cm; earlier descents stopped at z≈17-19 before clearing it. Never successfully grasped.
- Crinkled-foil bowl (yellow rim, metal interior/crumpled foil): x≈68-72, y≈-4 to -6.5; rim ~5-6 cm high. GRASP FAILED repeatedly (see below).
- White plate with red/pink concentric rings: x≈72-77, y≈-9 to -12 (right edge of agentview), shallow rim, never grasped.
- Open drawer: left side of agentview; black side panels, white wood-grain front; cylindrical metal pull-handle (vertical post with horizontal bar), handle output roughly image (0.41, 0.46); cabinet with gray drawer fronts to the left and right; dark speckled stovetop at back. Drawer handle likely at left (larger +y in agentview); it was visible in wrist image at the right edge — coordinate estimates uncertain, verify with wrist image before pushing/pulling.
- Cabinet base at top of agentview; +y toward image LEFT, +x toward image BOTTOM; +z up (foreshortened).

**Frames / cameras:**
- agentview: static front view; base at top, +x toward bottom of image, +y toward image left; height (+z) shows as upward on image.
- wrist: camera on gripper looking down past fingers; with yaw=0, +x toward top of wrist image, +y toward wrist image right; black finger pads at bottom edge; the spot on the table straight below the fingertips sits slightly below image center when gripper is high, and moves toward the bottom edge as gripper lowers.

**Move/grasp behavior:**
- Gripper closes ~0 cm ("partly closed" ~0.4 cm) and opens to ~8 cm.
- Many descents reported "stopped" mid-move (z clamped ~11-21 cm), especially over the bowl/plate area: near table-edge kinematic limits; retreat and re-center, don't repeat the same grasp.
- Tool at reset: x≈45.5, y≈0.2, z≈26.6, yaw≈0.

**Grasp attempts:**
- BOWL (rim grasp, yellow rim): multiple tries — descend to ~5-6 cm, close at rim, lift. Every attempt: gripper closed to ~0.2-0.4 cm, but bowl stayed on table. Root cause observed: in the wrist image the bowl consistently appears ABOVE/in front of the fingertips (roughly 40-55% image height, centered/upper-left), so closing pinches air/back-rim. Fingers always at the bottom edge. To do this right: shift the tool so the bowl is centered horizontally and sits right at the fingertips (lower part of wrist image), THEN descend, close, lift. Do not re-try the same grasp once it fails; retreat first.
- Never successfully grasped: bottle, plate, drawer handle (drawer not pushed/pulled).

**Mistakes to avoid:**
- Don't close the gripper while fingers are clearly in front of/behind the target; re-center first.
- Long moves OK when far (10-30 cm); 1-3 cm for final alignment.
- "stopped" = arm touched something: rise a few cm, adjust, retry once.
- Table height is z=0 (objects rest on table); bowl rim ~5-6 cm; grasp rim with fingertips 1-2 cm above table; can grasp rims/plates with fingers straddling the rim.

**Useful next experiments:** grasp the bottle (can-like, x≈61,y≈-1.8, hard tall), grasp the shallow plate (low rim, right side), push the open drawer closed (grasp handle, push toward -x toward base), then open it again — no failed repeats.