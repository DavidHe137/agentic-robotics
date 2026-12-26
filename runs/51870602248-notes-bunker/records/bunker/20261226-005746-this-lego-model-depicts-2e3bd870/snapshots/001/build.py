"""Dilapidated single-room shelter / bunker.

A small ruined room: crumbling brown walls with tan accents on a concrete-grey
floor slab, containing a simple bed, a rifle mounted on a technic stand, a
sack, and a small cache of money resting on a crate.
"""

import bricklayer as bl
from brickwright import TestContext

FLOOR = bl.Color.DARK_BLUISH_GRAY
WALL = bl.Color.REDDISH_BROWN
WALL_ACCENT = bl.Color.TAN
FLOOR_DARK = bl.Color.DARK_BROWN
BED_FRAME = bl.Color.DARK_BROWN
MATTRESS = bl.Color.WHITE
PILLOW = bl.Color.TAN
BLANKET = bl.Color.DARK_RED
HEADBOARD = bl.Color.DARK_BROWN
SACK_C = bl.Color.TAN
CRATE = bl.Color.DARK_BROWN
MONEY = bl.Color.GREEN
STAND = bl.Color.LIGHT_BLUISH_GRAY
RIFLE = bl.Color.BLACK
RUBBLE = bl.Color.REDDISH_BROWN
SLOPE = bl.Color.TAN


def add_column(build, x, y, height, main, accent):
    """A vertical 1x1 wall column of `height` bricks (top brick `accent`)."""
    z = 0.333
    for i in range(height):
        color = accent if (i == height - 1 and accent is not None) else main
        build.add(bl.brick(1, 1, 1, color=color), bl.Position(x, y, z))
        z += 1


def create_build():
    build = bl.LegoBuild()

    # ---- floor slab ----
    build.add(bl.plate(12, 4, color=FLOOR), bl.Position(0, 0, 0))
    build.add(bl.plate(12, 6, color=FLOOR), bl.Position(0, 4, 0))

    # ---- back wall (y = 9), two crumbled chunks ----
    back_heights = [3, 2, 3, 2, 1, 2, 3, 1, 3, 2, 3, 2]
    for x, h in enumerate(back_heights):
        accent = WALL_ACCENT if (x % 3 == 1) else None
        add_column(build, x, 9, h, WALL, accent)

    # ---- front wall (y = 0) with a central doorway gap (x = 5,6) ----
    front_heights = [2, 3, 2, 3, 2, 0, 0, 3, 2, 3, 2, 3]
    for x, h in enumerate(front_heights):
        if h > 0:
            accent = WALL_ACCENT if (x % 3 == 2) else None
            add_column(build, x, 0, h, WALL, accent)

    # ---- left wall (x = 0) ----
    left_heights = [2, 3, 2, 4, 3, 2, 3, 2, 3, 2]
    for y, h in enumerate(left_heights):
        accent = WALL_ACCENT if (y % 3 == 0) else None
        add_column(build, 0, y, h, WALL, accent)

    # ---- right wall (x = 11) ----
    right_heights = [3, 2, 3, 2, 3, 2, 4, 2, 3, 2]
    for y, h in enumerate(right_heights):
        accent = WALL_ACCENT if (y % 3 == 1) else None
        add_column(build, 11, y, h, WALL, accent)

    # ---- bed (back-left corner, x 1..5, y 6..8) ----
    build.add(bl.plate(4, 2, color=BED_FRAME), bl.Position(1, 6, 0.333))
    build.add(bl.plate(4, 2, color=MATTRESS), bl.Position(1, 6, 0.667))
    build.add(bl.tile(2, 2, color=PILLOW), bl.Position(1, 6, 1.0))
    build.add(bl.tile(2, 2, color=BLANKET), bl.Position(3, 6, 1.0))
    build.add(bl.brick(4, 1, 1, color=HEADBOARD), bl.Position(1, 8, 0.333))
    build.add(bl.brick(4, 1, 1, color=HEADBOARD), bl.Position(1, 8, 1.333))

    # ---- money cache: crate with money tiles ----
    build.add(bl.brick(2, 2, 1, color=CRATE), bl.Position(6, 1, 0.333))
    build.add(bl.Element("3069bpw2", MONEY), bl.Position(6, 1, 1.333))
    build.add(bl.Element("3069bpw2", MONEY), bl.Position(6, 2, 1.333))

    # ---- sack near the middle-right ----
    build.add(bl.Element("92590", SACK_C), bl.Position(9, 6, 0.333))

    # ---- rifle on technic stand (right side, barrel pointing front) ----
    stand = build.add(bl.Element("6541", STAND), bl.Position(10, 5, 0.333), name="stand")
    build.connect(
        bl.Element("30141", RIFLE),
        "post",
        to=stand.find_connector("open_stud"),
    )

    # ---- rubble ----
    build.add(bl.brick(1, 1, 1, color=RUBBLE), bl.Position(3, 2, 0.333))
    build.add(bl.slope(2, 2, 1, color=SLOPE), bl.Position(1, 2, 0.333))
    build.add(bl.brick(1, 1, 1, color=RUBBLE), bl.Position(10, 8, 0.333))

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = build.list_elements()

    def count(part_id, color=None):
        n = 0
        for el, n_ in counts.items():
            if el.ldraw_id == part_id and (color is None or el.color == color):
                n += n_
        return n

    tests.check("rifle assembled", count("30141") == 1, f"{count('30141')} rifle")
    tests.check("sack present", count("92590") == 1, f"{count('92590')} sack")
    tests.check("money tiles on cache", count("3069bpw2") == 2, f"{count('3069bpw2')} money tiles")
    tests.check("technic stand present", count("6541") == 1)
    tests.check("bed mattress", count("3660") + sum(1 for e in counts if e.bounding_box and e.bounding_box[0].x != 0 and (e.bounding_box[1].x - e.bounding_box[0].x) == 4.0 and (e.bounding_box[1].y - e.bounding_box[0].y) == 2.0) >= 1)
    tests.check("wall bricks", count("3259") + sum(1 for el in counts if el.bounding_box and (el.bounding_box[1].x - el.bounding_box[0].x) == 1 and (el.bounding_box[1].z - el.bounding_box[0].z) in (1.1666666666666667,)) >= 50, "collapsed wall count")
    tests.check("rubble slope present", sum(1 for el in counts if el.bounding_box and (el.bounding_box[1].z - el.bounding_box[0].z) == 1.0 and (el.bounding_box[1].x - el.bounding_box[0].x) == 2.0) >= 1)

    return tests.report()
