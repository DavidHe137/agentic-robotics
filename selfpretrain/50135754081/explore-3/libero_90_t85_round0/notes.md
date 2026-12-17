Scene notes (table top ~z=0 reference; tool point is what you get in state):

Layout (agentview: robot base at top of image, +x toward bottom of image, +y toward image left):
- Brown plastic 3-compartment organizer tray near the base (small x), roughly x≈40-46, y≈-4. Left (image-left, +y) section split into two stacked small cells; right (image-right, -y) section is one large empty cell. Height ~8-10 cm.
- White textured mug with handle on its +y side (wrist image right), thin metal-ish rim, top height ~9-10 cm, outer diameter ~7-8 cm. Tool reached rim at x≈53, y≈0.1, z≈13.5. Rim-grasp FAILED twice (fingers closed to 0.2-0.4 cm inside the rim; mug never came up on lift). Grasp-at-body-mid-height (z=8.4) stopped against rim; closing again stayed inside rim. The rim is too wide to clamp from outside with this parallel gripper.
- Black book / thick DVD case, standing upright and tilted, spine facing the white mug. Roughly x≈57-58, y≈-6, height ~13-14 cm, thickness ~2 cm. Grasp by spine faces WORKED: fingers spread on the two slab faces, close, lift — book came along and was carried. It was released back onto the table, leaning against the white mug (final position x≈55, y≈-6, tilted).
- Red patterned mug with white interior, bottom-left of agentview (large +x, +y). Tool reached rim at x≈62-67, y≈7.8-14, z≈12.6; rim grasp FAILED again (closed inside rim, mug stayed on table). Handle is on -y side (wrist image left), mid-height ~6 cm. No handle grasp successfully completed — moving toward handle stopped, and the gripper was opened/raised afterward; red mug remains at x≈62-67, y≈10-14, rim ~11-12 cm.
- Background: potted plant top-left back edge, shelving unit top-right back edge.

Camera behavior: agentview +x toward bottom edge, +y toward image left. Wrist: +x toward top of image, +y toward image right; finger pads at bottom edge; the spot straight below fingertips sits slightly below image center when high, moves toward bottom edge as gripper lowers. Yaw=0 throughout.

Moves: "stopped" means an object/floor/table was touched — lift a few cm and correct. Gripper: open=8 cm wide; closed reads 0-0.4 cm; "partly closed" during close = contact.

Mistakes to avoid: do NOT rely on mug rim grasps with this gripper (fingers close inside the rim, nothing lifts). Book-style slabs (thin, standing) clamp well with fingers on the two slab faces. After a successful close, always lift to confirm the object tagged along; release by moving over open table and opening, then lift away. Book carried at z≈15-23 was stable but kept the book tilted; placing in the organizer needs care — the organizer edge collided with the arm/forearm during the attempt, so lift before tilting/placing.

Working grasp recipe observed: fingers on either face of the slab/body of a thin object, close ~0.1-0.4 cm, lift 8-12 cm, confirm, carry at z≈15-20.