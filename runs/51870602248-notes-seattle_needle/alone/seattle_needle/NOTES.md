# Space Needle — handoff notes (session 1)

## Parser facts (verified)
- tools/lparse.py: resolves refs (1) including-file dir, (2) parts/, (3) p/. Backslashes converted.
- Measured bounds (after all transforms):
  - 3003.dat: x,z ∈ ±20, y ∈ -4..24. body box ±16 in x,z, y 4..24; face quads at z=±20 (x ±20, y 0..24); tube radius 8 y 4..24; studs (stug-2x2: 4 studs radius 6) y -4..0 at (±10,±10).
  - 3004.dat (1x2): x∈±20, z∈±10, y∈-4..24; studs at x=±10 radius 6.
  - 3010.dat: x∈±40 (80 long), z∈±10, y∈-4..24. 1x4 brick.
  - 6111.dat: x∈±100 (200 long), z∈±10, y∈-4..24. 1x10.
  - 7212.dat (6x6 round tile): x,z ∈ ±60, y ∈ 0..8. Flat bottom at local y=0; rim cylinder radius 60 y 0..4; cylinder radius 60 y 4..7; edge/ring at y=7 (radius 60 edge, ring59); top rim "tndis" at y=7..8 (radius 59); stud patches at y ∈ 4..8: center 3x3 patch (stug4-3x3.dat: 4 studs radius 6) + 4 rim rows at radius 40 (stug4-1x3? stug4-1x2?). Unflipped = studs UP.
  - 104.dat (antenna): x,z ∈ ±5, y ∈ -145..0. Base disc radius 5 at y=0; neck radius 4 y -3..-32; cone flare y -32..-34; rod radius 2 y -34..-141; ball radius 4 at y=-141 (bottom of ball at -145). Antenna points DOWN in local frame. Flip matrix [[1,0,0],[0,-1,0],[0,0,1]] → points up: base disc at 0, rod 0→141, ball tip at 145.
  - Brick stored orientation: studs point DOWN (studs at local y∈-4..0; body at local y∈0..24). LDraw classic.
  - For stacked bricks (bodies at 24 LDU spacing) use flipY ([[1,0,0],[0,-1,0],[0,0,1]]): body -24..0, studs 0..4. Place at ty → body ty-24..ty, studs ty..ty+4. Bottom brick flat-bottom at ty-24, stack spacing 24, studs of lower brick hidden in upper brick's body.
- Reference convention: use `ldraw/parts/<name>.dat` paths (ldraw symlink to the real parts tree) in model.ldr.
- No type-2/3/4/5 in model.ldr; only type-0 comments and type-1 part refs.
- Flat refs. Weight codes: white=15, red=4.

## Design (settled, in world units, +y up)
- Base tile 7212: flipped R_z(180°) (x→-x, y→-y, z→z) at translation (0, 8, 0). Flat side (local y=0) at world y=8; body 0..8; studs 0..4 (buried under legs; feet rest on flat top at y=8).
  - legs rest on base flat side at y=8.
- Legs: 1x4 bricks (3010), NO flip, tilted β=20° outward from vertical, at azimuths 0°, 120°, 240°.
  - Geometry: local x ∈ -40..40 (80 long). Bottom end center at radius r_bot≈33, y=8. Top end at radius 33-27.4≈5.6, y=83.2 (embeds ~5.2 into hub bottom body 78..102). Bottom radius 33 < base radius 60 ✓. Base footprint 120 wide; hub 40 wide; leg stance ~45-50 wide.
  - Computed as R_y(φ)·R_z(90°−β) with translation; verify numerically via tools/lparse.py bounds (scratch quad via temporary .ldr or direct matrix math).
- Hub: 3x 2x2 bricks (3003), flipped, stacked (body 78..102 red, 102..126 white, 126..150 white):
  - ty=102 red (3003): body 78..102, studs 102..106.
  - ty=126 white: body 102..126, studs 126..130.
  - ty=150 white: body 126..150, studs 150..154.
- Saucer 7212 unflipped: flat bottom at world y=154 (studs 150..154 from top hub brick — flush): body 154..162, studs 158..162.
- Antenna 104 flipped flipY: base disc at world y=162 (saucer flat top). Rod to 162+141=303; ball tip at 162+145=307.
- Total model height ≈ 307 (base 0..8, hub 78..150, saucer 154..162, tip 307).

## Parts list (id, count, position/orientation)
- 7212 (6x6 round tile): 1, flipped R_z(180°) at (0,8,0). [base, white 15]
- 3010 (1x4 brick): 3, tilted 20° at azimuths 0/120/240. [legs, white 15]
- 3003 (2x2 brick): 3 (red 3003 flipped ty=102; two white, ty=126, 150). [hub]
- 7212: 1, unflipped at translation (0,154,0). [saucer, white 15]
- 104 (antenna): 1, flipY at (0,162,0). [antenna, white 15]
- Weights: white=15, red=4.
- ~8 type-1 refs total.

## Next steps
1. Find 1x5? NOT NEEDED — use 1x4 legs (3010) with β=20° (embed ~5 into hub bottom at 78). ✓ settled.
2. Compute leg orientation numerically (Python matrix math), verify via tools/lparse.bounds_of_part (scratch .ldr or direct matrix translation math). legs: R_y(φ)·R_z(90°−β), bottom end at radius r_bot=33, y=8.
3. Write model.ldr (type-0 header with metadata + notes; type-1 flat refs; ldraw/parts/ paths).
4. Write tools/mparse.py: full-model parser/loader. Check: every ref resolves to a real catalogue part; per-part world bounds; pairwise overlap/touch:
   - base flat top (y=8) ↔ leg bottoms (y=8);
   - leg tops (y≈83) ↔ hub bottom body range (78..102) ✓ embed;
   - hub stud tops (154) ↔ saucer flat bottom (154) ✓;
   - saucer flat top (162) ↔ antenna base disc (162) ✓;
   - single connected component.
5. Verify no collisions beyond intended contact (e.g. antenna rod vs legs, saucer vs hub).
6. Deliver model.ldr at workspace root; all parts resolve.

## Gotchas
- Saucer 7212 frame: unflipped (flat bottom local y=0, studs 4..8) — placed at ty=154 → body 154..162, studs 158..162.
- Base 7212: flipped R_z(180°) about origin then translate (0,8,0) → flat side top at 8, studs 0..4 (buried).
- Antenna 104 flip matrix: [[1,0,0],[0,-1,0],[0,0,1]] (pure Y flip), base disc stays at y=0 local, rod up.
- 3010 legs do NOT need flipY (stud direction doesn't matter visibly; studs tuck into hub/base).
