import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Tan ground base (8x8)
    build.add(bl.plate(8, 8, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Tail sweeping down the left side: thick at the back (low y), tapering to a white tip at the front (high y)
    for z in (1 / 3, 2 / 3, 1):
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 0, z), name=f"tail_back_{z}")
    for z in (1 / 3, 2 / 3):
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 2, z), name=f"tail_mid_{z}")
    build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (0, 4, 1 / 3), name="tail_front")
    build.add(bl.plate(2, 2, color=bl.Color.WHITE), (0, 6, 1 / 3), name="tail_tip")

    # Body: orange back rising above a pinched white muzzle, sitting fox silhouette
    build.add(bl.brick(6, 2, color=bl.Color.ORANGE), (2, 2, 1 / 3), name="back_low")
    build.add(bl.brick(6, 2, color=bl.Color.WHITE), (2, 4, 1 / 3), name="chest_low")
    build.add(bl.brick(6, 2, color=bl.Color.ORANGE), (2, 2, 4 / 3), name="back_high")
    build.add(bl.brick(2, 2, color=bl.Color.WHITE), (4, 4, 4 / 3), name="muzzle_low")

    # Head: orange 6x2 on the back body, spanning the full body width
    build.add(bl.brick(6, 2, color=bl.Color.ORANGE), (2, 2, 7 / 3), name="head")

    # Ears: small orange 45-degree slope wedges on the head corners, rising toward the back
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (2, 2, 10 / 3), name="ear_left")
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (7, 2, 10 / 3), name="ear_right")

    # Eyes: two distinct black 1x1 bricks on the head's front row, above the muzzle, 1-stud from the ears
    build.add(bl.brick(1, 1, color=bl.Color.BLACK), (3, 3, 10 / 3), name="eye_left")
    build.add(bl.brick(1, 1, color=bl.Color.BLACK), (6, 3, 10 / 3), name="eye_right")

    # Muzzle: white 2x2 snout on the chest, in front of the head
    build.add(bl.brick(2, 2, color=bl.Color.WHITE), (4, 4, 7 / 3), name="muzzle")

    # Nose: black 2x1 at the muzzle tip, below the eyes
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (4, 5, 10 / 3), name="nose")

    # Front paws: black 2x1 bricks on the base in front of the chest
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 6, 1 / 3), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (5, 6, 1 / 3), name="paw_right")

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
    tests.check("white chest, muzzle, and tail tip", white == 4, f"{white} white parts")
    tests.check("black paws, eyes, and nose", black == 5, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("tan ground base", tan == 1, f"{tan} tan parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("20-part build", build.brick_count == 20, f"{build.brick_count} parts")
    return tests.report()
