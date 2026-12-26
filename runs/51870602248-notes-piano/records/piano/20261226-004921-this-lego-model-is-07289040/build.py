import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ---- Base slab (full footprint x 0..16, y 0..12, z 5..6) ----
    base = bl.fill_box((0, 0, 5), (16, 12, 6), bl.Color.WHITE)
    build.extend(base, (0, 0, 5))

    # ---- Upper housing (y 4..12, z 6..8) ----
    upper = bl.fill_box((0, 4, 6), (16, 12, 8), bl.Color.WHITE)
    build.extend(upper, (0, 4, 6))

    # ---- Legs: 5-stack technic bricks at each corner footprint ----
    for (x, y) in [(1, 1), (14, 1), (1, 10), (14, 10)]:
        leg = build.add(bl.Element("6541", bl.Color.WHITE), (x, y, 0))
        for _ in range(4):
            leg = build.stack(bl.Element("6541", bl.Color.WHITE), leg)

    # ---- Keyboard: tan deck plate + black keys on back row ----
    build.add(bl.plate(16, 2, bl.Color.TAN), (0, 0, 6))
    for x in [1, 2, 4, 5, 6, 8, 9, 11, 12, 13]:
        build.add(bl.plate(1, 1, bl.Color.BLACK), (x, 1, 19 / 3))

    # ---- Hinge base: four hinge tiles along the back edge of the housing ----
    for i in range(4):
        build.add(
            bl.Element("4625", bl.Color.WHITE),
            (4 * i, 11, 8),
            name=("h0" if i == 0 else None),
        )

    # ---- Lid sub-model: 4213 hinge car roofs + shared panel + music rest ----
    lid = bl.LegoBuild()
    for i in range(4):
        lid.add(bl.Element("4213", bl.Color.WHITE), (4 * i, 0, 0))
    lid.add(bl.plate(16, 8, bl.Color.WHITE), (0, -4, 1 / 3))
    lid.add(bl.plate(16, 2, bl.Color.WHITE), (0, -4, 2 / 3))

    build.connect(
        lid,
        lid.find_connector("hinge_6_in", toward=bl.Direction.RIGHT),
        to=build.named("h0").find_connector("hinge_6_on"),
        mounting=bl.Mounting(angle=-30),
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
