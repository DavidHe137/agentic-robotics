Scene notes (exploration, kitchen-table simulator, Franka Panda + 8cm parallel gripper):

Objects observed (world frame: base at back, +x forward/away from base toward viewer, +y = robot's left/image-left in agentview, +z up):
- Bottle (dark green, cork cap, ~13cm tall): first observed near tool over it at (44.5,-0.6,25.4); later tool centered over it at (45.4,3.3) with cork under fingers at z≈8.7. Tried pinch-grasping neck (z≈6.8) and body (z≈5.8): gripper closed to 0.4/0.2 cm but the bottle never lifted; both times the bottle stayed on the table.
- Patterned bowl (white/black swirl, thin gold rim, ~17-18cm diameter): center of table-ish, world roughly x≈54-57, y≈-4 to -4.5, z≈0-5. Tried pinching rim region at z≈3.8: gripper closed 0.4cm but bowl stayed put. Seems the rim pinch doesn't lift it (parallel fingers 8cm apart can't span a wide rim and there is no handle to pinch).
- Open drawer (left cabinet side, +y): white slatted drawer front with gray vertical-ish dark handle along its right edge; partially pulled out toward +x (viewer). Grasped the vertical handle: closed to 0.6-0.9cm, then pulled +12cm toward viewer: it moved and the arm stopped when it hit the drawer/bottle area. Good grasp technique on the handle itself; drawer moves along +x.
- Wooden planks (right side, -y): 2-3 stacked/tilted light-oak planks on a dark reddish-brown base mat; around (69.7,-6.9) direction, never successfully pinched.
- Other: white/gray block (left, near drawer), back cabinets with drawers and handles (left and right, black/gray).

Cameras: agentview fixed from front; +x forward (bottom of image), +y image-left, base at top — good for overall layout, foreshortens heights. Wrist camera looks down past fingers; top of image = +x, bottom = fingers/spot, +y = image right. Getting the spot-below-fingertips alignment usually needs both +x nudges (move forward until object is at bottom-center of wrist image) and ±y nudges. The two cameras disagree slightly on orientation; wrist image is more reliable for alignment since fingers are visible.

Heights/approach: tool point = between the fingertips; fingers extend downward from the tool point. Low z (4-6cm) over a tall object means fingers wrap the lower body; z≈10cm over the bottle/cork region pinched thin items and still didn't lift (possibly the bottle is light/delicate, or the pinch was at the neck instead of the wide body). Grasping far/low objects while approaching can "stop" (arm touched the object/drawer). When a move ends stopped, lift up 3-6cm, move sideways away, then re-approach.

Grasps: drawer handle — WORKED (closed 0.6cm; drawer pulled +x). Bottle — FAILED twice. Bowl rim — FAILED.

Mistakes to avoid: don't center on the bottle cork/neck and close — bottle body may be missed or slip; for a bottle, get lower (body, z≈5cm) and try once more or move to a different object; don't move +x toward an object one at a time assuming clearance (hit bottle/drawer); when "stopped", back off up first, not sideways into the same spot; avoid re-trying a failed grasp the same way — switch objects.

Useful memory of current state: drawer slightly pulled out on the left; bottle standing at roughly (45,3,0-13); bowl at (55,-4,0-5); planks on right at roughly (68,-7). Gripper was open (7.8cm) after retracting.