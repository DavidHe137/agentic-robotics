Scene notes (observed, from tool-point coordinates in cm):

Layout (base frame): wooden table, z=0 at table surface. Robot (white/gray, Franka-style) occupies top-center/back. Agentview: robot base at top of image; +x toward bottom, +y toward image-left. Wrist camera (yaw 0): +x toward image top, +y toward image right; finger pads at bottom edge.

Objects:
- Mug (white body, yellow/gold vertical stripe, gold loop handle): center ~ x=54, y=-2; height ~8–9 cm (rim ~z=9), handle on the -y side (wrist image-left edge; seen at handle offset y≈-6). Everything failed to lift it. Close attempts at (54,-1.6) z=5.7 (body/interior, fingers ended inside the bowl rim — wrist showed the mug interior filling frame, pads only at bottom corners), and at (54,-6.9) z=9.3 (handle side — handle sat image-left of the finger gap; pads at bottom-center, nothing caught). A "push" (closed gripper, +3 cm x from same position) showed the tool moved with fingers over the rim interior but the mug stayed put. Yield 0.2–0.4 cm finger width either way. There is no visible reliable grasp for the mug in this sim.
- Black book/binder (thin, ~10 cm tall standing, front-left): ~ x=47, y=+10. Axis runs along y; white edge on its right (wrist image-right). Attempt at (48.2,10.6) descended to z=11.2 then "stopped" — arm reached/touched the book edge (book top ≈9–10 cm). Re-approach (z=13.2, open 7.8–8.0 cm) closed to 0.4 cm but the lift (+8 cm) did not move the book; it stayed standing. A gentle +y 2 cm push with closed gripper (z=14.4) and a following lift did not shift or tip it either — it holds standing. Approaching lower than ~11 cm risks the "stopped" contact; go in open, close only above ~10 cm.
- Brown 3-compartment organizer tray: center-right, ~ x=40–60, y=+2..+12, height ~7 cm; no drawers/hinges, static. Tool can hover over it at z=17–23 cm without collision.
- Snake plant in round gray pot: back-left, behind robot base (visual only, not reached).
- Shelf column with dark contents: far-right background (visual only).

Tool/grasp behavior: open gripper reaches ~7.8–8.0 cm; "close" reaches ~0.2–0.4 cm even with nothing between the fingers (e.g., when the fingers are over empty air, the wrist shows the mug interior/table). Several mug/handle tries closed but the mug never moved — the pads were either inside the mug rim interior or off to the side of the handle; interior visible from a close wrist view means fingers are not flanking the object. Grasps in this sim appear unreliable/non-holding; verify with agentview each lift.

Move/effect mapping: agentview +x moves down-image, +y moves toward image-left; wrist +y moves image-right. Yaw rotates the tool frame (yaw=0.7 and yaw=-1.0 both changed the wrist composition as expected and reverted cleanly to yaw=0.01).

Mistakes to avoid: don't descend toward the book below z≈11 without checking contact (it stops hard); don't reuse a failed grasp blindly — change z/position or accept the grasp will not lift; don't push the mug/book expecting motion — the sim appears to let objects stay put. Long moves (10–30 cm) are cheap; close in only for final alignment.

Safe defaults: start ~x=48, y=0–1, z=23 cm, open; mug approach should start high (z≈25) then descend; book approach should enter from open fingers above ~z=12 with close only after the fingers flank the spine; tray is a static backdrop.

Exploration status: mug grasps (rim, body, handle, push) all failed; book grasp and push both failed; tray static; yaw/orientation conventions verified.