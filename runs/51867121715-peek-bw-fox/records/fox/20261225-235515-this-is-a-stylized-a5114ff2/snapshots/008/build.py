import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Tan ground base (8x8)
    build.add(bl.plate(8, 8, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Tail wrapping the left side: orange plates with a white tip at the front-left corner
    build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 2, 1 / 3), name="tail_a")
    build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 4, 1 / 3), name="tail_b")
    build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 3, 2 / 3), name="tail_c")
    build.add(bl.plate(2, 2, color=bl.Color.WHITE), (0, 0, 1 / 3), name="tail_tip")

    # Body layer 1 (bottom): white chest (front) + orange back
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (2, 2, 1 / 3), name="chest_1")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (2, 4, 1 / 3), name="back_1")

    # Body layer 2
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (2, 2, 4 / 3), name="chest_2")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (2, 4, 4 / 3), name="back_2")

    # Body layer 3
    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (2, 2, 7 / 3), name="chest_3")
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (2, 4, 7 / 3), name="back_3")

    # Snout: white 2x2 centered on the chest top
    build.add(bl.brick(2, 2, color=bl.Color.WHITE), (3, 2, 10 / 3), name="snout")

    # Neck: orange 4x2 on the back body, raising the head
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (2, 4, 10 / 3), name="neck")

    # Nose: black 2x1 cap on the snout's front row
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (3, 2, 13 / 3), name="nose")

    # Head: orange 4x2 on top of the neck
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (2, 4, 13 / 3), name="head")

    # Eyes: black 1x1 on the head's front row, flanked by the ears
    build.add(bl.brick(1, 1, color=bl.Color.BLACK), (3, 4, 16 / 3), name="eye_left")
    build.add(bl.brick(1, 1, color=bl.Color.BLACK), (4, 4, 16 / 3), name="eye_right")

    # Ears: orange slopes on the head's side corners, rising toward the back
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (2, 4, 16 / 3), name="ear_left")
    build.add(bl.slope(1, 2, color=bl.Color.ORANGE), (5, 4, 16 / 3), name="ear_right")

    # Front paws: black 2x1 bricks on the base in front of the chest
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 1, 1 / 3), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (4, 1, 1 / 3), name="paw_right")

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
    tan = sum(1 for p in elements if p.content.color == bl.Color.TAN)
    slopes = sum(1 for p in elements if "Slope" in p.content.spec.name)

    tests.check("orange body-dominant build", orange >= 8, f"{orange} orange parts")
    tests.check("white chest, snout, and tail tip", white == 5, f"{white} white parts")
    tests.check("black paws, eyes, and nose", black == 5, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("tan ground base", tan == 1, f"{tan} tan parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("22-part build", build.brick_count == 22, f"{build.brick_count} parts")
    return tests.report()
