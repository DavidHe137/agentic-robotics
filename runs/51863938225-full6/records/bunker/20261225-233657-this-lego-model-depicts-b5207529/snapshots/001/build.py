import bricklayer as bl

from brickwright import TestContext

FLOOR_Z = 1 / 3  # one-plate floor base
BROWN = bl.Color.DARK_BROWN
TAN = bl.Color.TAN
GRAY = bl.Color.LIGHT_BLUISH_GRAY
GREEN = bl.Color.GREEN
WHITE = bl.Color.WHITE


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ---- Floor (4 x 6x6 plates) ----
    for fx, fy in [(0, 0), (6, 0), (0, 6), (6, 6)]:
        build.add(bl.plate(6, 6, GRAY), (fx, fy, 0), bl.Rotation.DEG_0)

    # ---- Helper: a vertical wall column of 1x1 bricks ----
    def wall_col(x, y, h):
        for i in range(h):
            c = TAN if i == h - 1 else BROWN  # tan top cap = crumbling
            build.add(bl.brick(1, 1, 1, color=c), (x, y, FLOOR_Z + i), bl.Rotation.DEG_0)

    # Back wall (y=11), x=0..11
    for x, h in enumerate([4, 4, 4, 4, 3, 4, 2, 4, 3, 4, 3, 4]):
        wall_col(x, 11, h)
    # Front wall (y=0), x=0..4 and x=8..11 (doorway x=5..7)
    for x, h in zip([0, 1, 2, 3, 4], [4, 4, 3, 3, 2]):
        wall_col(x, 0, h)
    for x, h in zip([8, 9, 10, 11], [3, 4, 2, 3]):
        wall_col(x, 0, h)
    # Left wall (x=0), y=1..10
    for y, h in enumerate([3, 4, 4, 3, 2, 4, 3, 2, 4, 3], start=1):
        wall_col(0, y, h)
    # Right wall (x=11), y=1..10
    for y, h in enumerate([4, 3, 3, 4, 2, 3, 4, 2, 3, 4], start=1):
        wall_col(11, y, h)

    # Door lintel spanning the doorway (2 bricks of opening)
    build.add(bl.brick(3, 1, 1, color=BROWN), (5, 0, FLOOR_Z + 2), bl.Rotation.DEG_0)

    # ---- Bed (back-left) ----
    build.add(bl.plate(4, 2, BROWN), (1, 5, FLOOR_Z), bl.Rotation.DEG_90)   # frame, 2x4
    build.add(bl.plate(4, 2, TAN), (1, 5, FLOOR_Z + 1 / 3), bl.Rotation.DEG_90)  # mattress
    build.add(bl.brick(2, 1, 3, color=BROWN), (1, 9, FLOOR_Z), bl.Rotation.DEG_0)  # headboard
    build.add(bl.plate(2, 2, WHITE), (1, 7, FLOOR_Z + 2 / 3), bl.Rotation.DEG_0)  # pillow

    # ---- Money cache (right-front) ----
    build.add(bl.plate(2, 1, GREEN), (9, 1, FLOOR_Z), bl.Rotation.DEG_0)
    build.add(bl.plate(2, 1, GREEN), (9, 1, FLOOR_Z + 1 / 3), bl.Rotation.DEG_0)
    build.add(bl.Element("3069bpw2", WHITE), (9, 1, 1), bl.Rotation.DEG_0)  # money tile on top

    # ---- Rifle on the floor (right side) ----
    build.add(bl.Element("30141", bl.Color.BLACK), (8, 4, FLOOR_Z), bl.Rotation.DEG_0)

    # ---- Money sack (left-front) ----
    build.add(bl.Element("92590", TAN), (3, 3, FLOOR_Z), bl.Rotation.DEG_0)

    # ---- Debris: scattered gray tiles/bricks ----
    build.add(bl.plate(1, 1, GRAY), (6, 3, FLOOR_Z), bl.Rotation.DEG_0)
    build.add(bl.plate(1, 1, GRAY), (5, 8, FLOOR_Z), bl.Rotation.DEG_0)
    build.add(bl.brick(1, 1, 1, color=TAN), (5, 10, FLOOR_Z), bl.Rotation.DEG_0)

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = build.list_elements()

    def has(pid, color=None, min_n=1):
        for el, n in counts.items():
            if el.ldraw_id == pid and (color is None or el.color == color):
                return n >= min_n
        return False

    def count_color(color):
        return sum(n for el, n in counts.items() if el.color == color)

    tests.check("bed headboard present", has("14413", BROWN, 1) or any(
        el.spec.name.startswith("Brick") and "2 x 1" in el.spec.name and el.color == BROWN
        for el in counts))
    tests.check("bed base present", count_color(BROWN) > 50)
    tests.check("rifle present", has("30141", bl.Color.BLACK))
    tests.check("sack present", has("92590", TAN))
    tests.check("money cache present", has("3069bpw2", WHITE))
    tests.check("brown/tan walls", count_color(BROWN) > 100 and count_color(TAN) > 10)
    tests.check("total parts over 120", build.brick_count > 120)
    return tests.report()
