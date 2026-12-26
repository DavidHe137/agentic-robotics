# Red Open-Top Sports Car - design notes (continuation)

## Constraints
- Only type-0 comments/metadata + type-1 part/submodel references in model.ldr.
- No type-2/3/4/5 geometry, no invented part IDs, no custom geometry.
- Every leaf reference must resolve to a real part in ./ldraw/parts.
- If MPD submodels are used, embed them and build them from catalogued parts.
- No collisions/floating parts; single connected component.

## Environment
- Workspace: current dir. `ldraw -> /home/runner/ld/ldraw` (symlink).
- Parts at ./ldraw/parts (25237 .dat files + s/ subfiles).
- No ldrlight / povray / viewer. Verify parts by grep + existence check.

## Coordinate convention (from models/car.ldr)
- Car along z: front = -z, rear = +z. x = width, y = up (vertical).
- Stud pitch 8mm; 1 stud = 8mm; 4 studs = 32mm (x from -12..+12? actually studs at ±16 for 4x? see car.ldr: 3031 4x4 at origin, x-offsets ±30 for wheels).
- Type-1 line: `1 <color> <x> <y> <z> <row-major 3x3 rotation> <filename>`.
- Identity rotation: `1 0 0 0 1 0 0 0 1`.
- Sample car placement: bumpers 4315 at z=+/-90; wheels at x=+/-30, y=+6, z=+/-60; wheel mount 4600 at z=+/-60, x=0? Actually sample: `1 7 0 0 60 1 0 0 0 1 0 0 0 1 4600.dat` (rear, x=0, y=0, z=60) and front (z=-60). Wheels at x=+/-30 so they stick out past chassis (chassis 4x4 spans x -16..+16).

## Colors
- 0 black, 4 red, 14 yellow, 57 trans_orange, 15 white, 8 dark_grey, 7 light_grey, 1 blue, 13 pink
- Translucent: 57 trans_orange

## Design (red open-top sports car)
- Chassis/body: red plates with a cockpit gap (open top). Use black interior floor + black seat inside cockpit.
- Hood (nose, front) and rear deck in red; black racing stripes (thin black plates 1x1 or 1xN) running front-to-back on centerline over hood+deck and along cockpit edges.
- Yellow accents: yellow 1x1 (or 2x2?) plate at nose tip and tail tip.
- Headlights: 2 trans_orange (57) round/cone parts on the nose front.
- Wheels: black tires + grey rims at x=+/-30, y=+6, z=+/-40 (front/rear); wheel mounts 4600.dat at z=+/-40.
- Windscreen: 3823.dat (Windscreen 2x4x2) black/black or 39 (trans_light_blue?) - check sample: used `1 39 0 -88 -30 ... 3823.dat` with color 39. Color 39 = ? check ldconfig. (Probably trans_light_blue? Actually 39 might be light_gray... need check.) Use black/dark.
- Seat: 4079.dat minifig seat 2x2 (black). Steering: 3829c01.dat.

## Parts to verify (grep + existence)
- Plates: 4x4 (3031), 2x4 (3020), 2x3 (3021), 1x2 (?), 1x4 (?), 2x6 (?), 4x6, 2x2 (3022), 1x1 (3024), 1x3 (3623), 4x2 (?)
- Bricks: 3001..3006 (1x1 .. 1x4?); 3005 = Brick 1x1 hex? check
- Round/cone headlight parts
- Chassis/bumper 4315, mudguard 3788, windscreen 3823, seat 4079, steering 3829c01, roof holder 4214/4213
- Wheels: 3641 (tyre) + 4624 (rim); alternative modern wheels
- Wheel mount 4600
