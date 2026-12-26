import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    BASE = bl.Color.DARK_BLUISH_GRAY
    LEG = bl.Color.WHITE
    DECK = bl.Color.TAN
    SPIRE = bl.Color.LIGHT_BLUISH_GRAY
    TIP = bl.Color.RED

    # Plaza
    build.add(bl.plate(16, 16, color=BASE), (0, 0, 0), anchor=bl.Anchor.CENTER, name="base")

    # Legs: wide at the bottom, tapering inward as they rise
    leg_z = 0.333
    for cx, cy in [(-4, -3), (4, -3), (-4, 3), (4, 3)]:
        build.add(bl.brick(4, 2, color=LEG), (cx, cy, leg_z), anchor=bl.Anchor.CENTER)
        leg_z += 1.0
        build.add(bl.brick(4, 2, color=LEG), (cx, cy, leg_z), anchor=bl.Anchor.CENTER)
        leg_z += 1.0
        build.add(bl.brick(3, 2, color=LEG), (cx, cy, leg_z), anchor=bl.Anchor.CENTER)
        leg_z += 1.0
        build.add(bl.brick(3, 2, color=LEG), (cx, cy, leg_z), anchor=bl.Anchor.CENTER)
        leg_z += 1.0
        while leg_z < 21.333:
            build.add(bl.brick(2, 2, color=LEG), (cx, cy, leg_z), anchor=bl.Anchor.CENTER)
            leg_z += 1.0

    # Saucer observation deck
    deck = build.add(bl.Element("50990b", DECK), (0, 0, 22.0), anchor=bl.Anchor.CENTER, name="deck")

    # Slender spire rising from the saucer
    spire_z = 22.333
    for i in range(9):
        build.add(bl.brick(1, 1, color=SPIRE), (0, 0, spire_z), anchor=bl.Anchor.CENTER)
        spire_z += 1.0
    # cone tip
    build.add(bl.Element("4589", TIP), (0, 0, spire_z), anchor=bl.Anchor.CENTER)

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("over 80 parts", build.brick_count > 80, f"{build.brick_count} parts")
    # Tall and slender: height at least 28 bricks, peak ratio
    height = build.bounding_box[1].z
    width = max(build.bounding_box[1].x - build.bounding_box[0].x,
                build.bounding_box[1].y - build.bounding_box[0].y)
    tests.check("tall and slender", height >= 28 and height / width >= 2.5,
                f"h={height:.1f}, w={width:.1f}")
    return tests.report()
