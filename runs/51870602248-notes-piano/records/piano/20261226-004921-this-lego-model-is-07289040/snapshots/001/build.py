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

    # ---- Hinge base (white) on the upper housing top ----
    h_base = build.add(bl.Element("3937", bl.Color.WHITE), (0, 6, 8), rotation=bl.Rotation.DEG_90)

    # ---- Lid sub-model: hinge top + panel + music rest ----
    lid = bl.LegoBuild()
    lid.add(bl.Element("3938", bl.Color.WHITE), (0, 6, 8), rotation=bl.Rotation.DEG_90)
    lid.add(bl.plate(16, 8, bl.Color.WHITE), (0, 4, 8))
    lid.add(bl.plate(16, 2, bl.Color.WHITE), (0, 10, 25 / 3))

    build.connect(
        lid, "hinge_12_in",
        to=h_base.find_connector("hinge_12_on"),
        mounting=bl.Mounting(angle=-25),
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
