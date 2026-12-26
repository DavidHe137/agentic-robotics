import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    b = bl.LegoBuild()

    # Ground base plate
    b.add(bl.plate(16, 16, bl.Color.LIGHT_BLUISH_GRAY), (-8, -8, 0), name="base")

    # Central column: 6x 2x2 light blue-gray bricks, z = 1/3 + k
    for k in range(6):
        z = (1 + 3 * k) / 3
        b.add(bl.brick(2, 2, color=bl.Color.LIGHT_BLUISH_GRAY), (-1, -1, z), name=f"col{k}")

    # Saucer observation deck: round 8x8 plate with 2x2 center studs
    sau = b.add(bl.Element("6177", bl.Color.WHITE), (-3, -3, 19 / 3), name="saucer")

    # Slender neck cone
    cone = b.add(bl.Element("98100", bl.Color.WHITE), (-1, -1, 20 / 3), name="neck")

    # Spire: 1x1 dark-gray brick on the cone's open stud
    sp = b.connect(
        bl.brick(1, 1, color=bl.Color.DARK_BLUISH_GRAY),
        "antistud",
        to=cone.find_connector("open_stud"),
        name="spire",
    )

    # Antenna: 4-high antenna on the spire's top stud
    ant = b.connect(
        bl.Element("3957a", bl.Color.ORANGE),
        "tube",
        to=sp.find_connector("stud"),
        name="antenna",
    )

    # Tapered legs: 4 diagonal 2x2 brick tiers, bottom tier z=1/3 (offset 5)
    # up to top tier z=10/3 (offset 2).
    for sx in (1, -1):
        for sy in (1, -1):
            for z, d in zip((10 / 3, 7 / 3, 4 / 3, 1 / 3), (2, 3, 4, 5)):
                b.add(
                    bl.brick(2, 2, color=bl.Color.WHITE),
                    (sx * d - 1, sy * d - 1, z),
                    name=f"leg_{sx}_{sy}_{d}",
                )

    return b


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("antenna top above 12 bricks", build.bounding_box[1].z >= 12.0)
    tests.check("at least 20 parts", build.brick_count >= 20)
    tests.check("saucer present", "saucer" in build.names)
    return tests.report()
