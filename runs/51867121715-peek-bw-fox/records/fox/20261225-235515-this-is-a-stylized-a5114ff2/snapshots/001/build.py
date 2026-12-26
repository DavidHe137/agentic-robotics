import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Base plate that grounds the fox
    build.add(bl.plate(6, 6, color=bl.Color.ORANGE), (0, 0, 0), name="base")

    # Body: two stacked layers of 4x2 orange bricks (base footprint 4x4)
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 1, 1), name="body_front")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 1), name="body_back")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 1, 4), name="body2_front")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 4), name="body2_back")

    # Chest: white 4x2 panel on the front of the body
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (1, 1, 7), name="chest")
    # Orange back continues above the lower layers
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 7), name="back1")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 10), name="back2")

    # White snout: 2x2 brick protruding at the front
    build.add(bl.brick(2, 2, color=bl.Color.WHITE), (2, 1, 10), name="snout")

    # Head: 4x2 orange brick on the back of the body
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 13), name="head")

    # Black nose on the front of the snout
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 1, 13), name="nose")

    # Small orange slopes for ears
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (1, 3, 16), name="ear_left")
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (4, 3, 16), name="ear_right")

    # Black paws at the front bottom
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (1, 0, 1), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (3, 0, 1), name="paw_right")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (1, 0, 4), name="paw_left2")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (3, 0, 4), name="paw_right2")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = list(build.flattened_placements)
    orange = sum(1 for p in elements if p.content.color == bl.Color.ORANGE)
    white = sum(1 for p in elements if p.content.color == bl.Color.WHITE)
    black = sum(1 for p in elements if p.content.color == bl.Color.BLACK)
    slopes = sum(1 for p in elements if "Slope" in p.content.spec.name)

    tests.check("orange body-dominant build", orange >= 8, f"{orange} orange parts")
    tests.check("white chest and snout", white == 2, f"{white} white parts")
    tests.check("black paws and nose", black == 5, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("17-part fox", build.brick_count == 17, f"{build.brick_count} parts")
    return tests.report()
