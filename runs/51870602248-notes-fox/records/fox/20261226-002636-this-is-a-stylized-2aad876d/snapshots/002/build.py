import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    O = bl.Color.ORANGE
    W = bl.Color.WHITE
    K = bl.Color.BLACK

    # --- butt / haunches: full base footprint behind the paws ---
    # butt row footprint: x 0..5, y 1..3 (6 x 3, split into 6x2 + 6x1)
    build.add(bl.brick(6, 2, 1, O), (0, 1, 0), name="butt_a")
    build.add(bl.brick(6, 1, 1, O), (0, 3, 0), name="butt_b")

    # --- black front paws ---
    build.add(bl.brick(2, 1, 1, K), (1, 0, 0), name="paw_left")
    build.add(bl.brick(2, 1, 1, K), (3, 0, 0), name="paw_right")

    # --- chest band (orange) rising at the front, over paws + butt ---
    build.add(bl.brick(6, 2, 1, O), (0, 0, 1), name="chest_band")

    # --- white chest ---
    build.add(bl.brick(4, 2, 1, W), (1, 0, 2), name="chest")

    # --- head (orange) ---
    build.add(bl.brick(4, 2, 1, O), (1, 0, 3), name="head_bottom")
    # z=4 row: orange cheeks, white snout, orange back centre
    build.add(bl.brick(2, 1, 1, O), (1, 0, 4), rotation=bl.Rotation.DEG_90, name="cheek_left")
    build.add(bl.brick(2, 1, 1, O), (4, 0, 4), rotation=bl.Rotation.DEG_90, name="cheek_right")
    build.add(bl.brick(2, 1, 1, W), (2, 0, 4), name="snout")
    build.add(bl.brick(2, 1, 1, O), (2, 1, 4), name="head_back")

    # --- ears: small orange slopes on the cheeks ---
    build.add(bl.slope(1, 2, 1, O), (1, 0, 5), name="ear_left")
    build.add(bl.slope(1, 2, 1, O), (4, 0, 5), name="ear_right")

    # --- black nose on the snout front ---
    build.add(bl.brick(2, 1, 1, K), (2, 0, 5), name="nose")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("orange is dominant color",
                sum(p.content.color == bl.Color.ORANGE for p in build.flattened_placements)
                > sum(p.content.color == bl.Color.WHITE for p in build.flattened_placements))
    tests.check("has black paws and nose",
                sum(p.content.color == bl.Color.BLACK for p in build.flattened_placements) == 3)
    tests.check("has two orange slope ears",
                sum(1 for p in build.flattened_placements if p.content.spec.name.startswith("Slope")) == 2)
    tests.check("has white chest + snout",
                sum(1 for p in build.flattened_placements if p.content.color == bl.Color.WHITE) == 2)
    return tests.report()
