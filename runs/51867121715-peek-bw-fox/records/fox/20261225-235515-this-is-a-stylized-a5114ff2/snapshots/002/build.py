import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Ground plate
    build.add(bl.plate(6, 6, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Front paws: black 2x1 bricks at the bottom front
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (1, 0, 1 / 3), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (3, 0, 1 / 3), name="paw_right")

    # Body layer 1 (orange, full footprint)
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 1, 1 / 3), name="body_front_1")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 1 / 3), name="body_back_1")

    # Body layer 2 (orange)
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 1, 4 / 3), name="body_front_2")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 4 / 3), name="body_back_2")

    # Body layer 3: chest (white) + back (orange)
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (1, 1, 7 / 3), name="chest_1")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 7 / 3), name="back_1")

    # Body layer 4: chest (white) + back (orange)
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (1, 1, 10 / 3), name="chest_2")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 10 / 3), name="back_2")

    # Head on the chest/back (orange 4x2)
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 2, 13 / 3), name="head")

    # Ears: small orange slopes on top of the head (rise toward the back)
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (1, 2, 16 / 3), name="ear_left")
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (4, 2, 16 / 3), name="ear_right")

    # Snout: white 2x2 protruding forward of the head over the body front
    build.add(bl.brick(2, 2, color=bl.Color.WHITE), (2, 0, 13 / 3), name="snout")

    # Nose: black 2x1 cap on the snout's front row
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 0, 16 / 3), name="nose")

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
    tests.check("white chest and snout", white == 3, f"{white} white parts")
    tests.check("black paws and nose", black == 3, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("total 17-part build", build.brick_count == 17, f"{build.brick_count} parts")
    return tests.report()
