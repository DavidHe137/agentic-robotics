import bricklayer as bl

from brickwright import TestContext

BLACK = bl.Color.BLACK
WHITE = bl.Color.WHITE
BLUE = bl.Color.BLUE


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # --- Black hull base: 8 x 20 footprint, 1 brick tall ---
    hull = bl.fill_box(bl.Position(-4, -8, 0), bl.Position(4, 12, 1), BLACK)
    build.extend(hull, (-4, -8, 0))
    hull_top = build.bounding_box[1].z  # physical top surface of the hull (~1.167)

    # --- White cockpit hood: tapered wedge on the nose section ---
    hood = bl.fill_slope(
        bl.Position(-2, -7, 1), bl.Position(2, -3, 2), toward=bl.Direction.FRONT, color=WHITE
    )
    build.extend(hood, (-2, -7, 1))

    # --- White shoulder walls: x -4..-2 and x 2..4, y -6..10, z 1..3 ---
    for x in (-4, 2):
        for y in range(-6, 10, 2):
            for z in (1, 2):
                build.add(
                    bl.brick(2, 2, color=WHITE),
                    bl.Position(x, y, z),
                )

    # --- White front rim strip: x -2..2, y -3..-1, z 1..3 ---
    for z in (1, 2):
        build.add(
            bl.brick(4, 2, color=WHITE),
            bl.Position(-2, -3, z),
        )

    # --- White back rim strip: x -2..2, y 2..3, z 1..3 ---
    for z in (1, 2):
        build.add(
            bl.brick(4, 1, color=WHITE),
            bl.Position(-2, 2, z),
        )

    # --- Blue-tinted canopy (curved windscreen) ---
    build.add(
        bl.Element("41883", bl.Color.TRANS_LIGHT_BLUE),
        bl.Position(-2, -3, 3),
    )

    # --- Blue-suited pilot, sitting in the recess ---
    pilot = bl.minifig(
        torso_color=BLUE,
        hips_color=BLUE,
        leg_color=BLUE,
        pose=bl.MinifigPose(left_leg=90, right_leg=90),
    )
    build.add_raw(
        pilot,
        bl.Pose(
            rotation=bl.Mat3.IDENTITY,
            translation=bl.Position(0, 0.5, hull_top),
        ),
    )

    # --- Side-mounted weapons: black barrel turrets on the shoulders ---
    for x in (-4, 2):
        build.add(
            bl.Element("2489", BLACK),
            bl.Position(x, 5, 3),
        )

    # --- Rear thrusters: black truncated cones on the rear deck ---
    for x in (-4, 2):
        build.add(
            bl.Element("98100", BLACK),
            bl.Position(x, 10, 1),
        )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=2)
    tests.check(
        "connected: hull + pilot as the one seated separate piece",
        build.num_connected_components == 2,
        f"components: {build.num_connected_components}",
    )

    from collections import Counter

    counts = Counter(pl.content.ldraw_id for pl in build.flattened_placements)

    tests.check(
        "canopy present (transparent light blue)",
        counts.get("41883", 0) >= 1,
        f"41883 count: {counts.get('41883', 0)}",
    )
    tests.check(
        "blue-suited pilot present",
        counts.get("973", 0) >= 1 and counts.get("3626bp01", 0) >= 1,
        f"torso(973): {counts.get('973', 0)}, head(3626bp01): {counts.get('3626bp01', 0)}",
    )
    tests.check(
        "two rear thrusters present",
        counts.get("98100", 0) >= 2,
        f"98100 count: {counts.get('98100', 0)}",
    )
    tests.check(
        "two side-mounted weapons present",
        counts.get("2489", 0) >= 2,
        f"2489 count: {counts.get('2489', 0)}",
    )
    tests.check(
        "hull is sizable (>= 60 bricks)",
        build.brick_count >= 60,
        f"brick_count: {build.brick_count}",
    )
    return tests.report()
