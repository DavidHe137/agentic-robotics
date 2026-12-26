import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Tan 8x8 ground base
    build.add(bl.plate(8, 8, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Tail sweeping along the +x (viewer-left) side: thick at the back, tapering to a white tip at the front
    for i, z in enumerate((1 / 3, 2 / 3, 1)):
        build.add(bl.plate(3, 2, color=bl.Color.ORANGE), (5, 0, z), name=f"tail_back_{i}")
    for i, z in enumerate((1 / 3, 2 / 3, 1)):
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (6, 2, z), name=f"tail_mid_{i}")
    for i, z in enumerate((1 / 3, 2 / 3)):
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (6, 4, z), name=f"tail_front_{i}")
    build.add(bl.plate(2, 1, color=bl.Color.WHITE), (6, 6, 1 / 3), name="tail_tip")

    # Body: orange spine rising behind a pinched white chest (sitting fox silhouette)
    for i, z in enumerate((1 / 3, 4 / 3, 7 / 3, 10 / 3)):
        build.add(bl.brick(4, 1, color=bl.Color.WHITE), (1, 2, z), name=f"chest_{i}")
    for i, z in enumerate((1 / 3, 4 / 3, 7 / 3, 10 / 3)):
        build.add(bl.brick(4, 1, color=bl.Color.ORANGE), (1, 3, z), name=f"spine_{i}")

    # Head: orange back band + white muzzle front band on the spine
    build.add(bl.brick(4, 1, color=bl.Color.ORANGE), (1, 3, 13 / 3), name="head_back")
    build.add(bl.brick(4, 1, color=bl.Color.WHITE), (1, 2, 13 / 3), name="muzzle")

    # Ears: small orange 45-degree slope wedges on the head corners, rising toward the back
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (1, 2, 16 / 3), name="ear_left")
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (4, 2, 16 / 3), name="ear_right")

    # Nose: black 2x1 on the muzzle tip
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 2, 16 / 3), name="nose")

    # Front paws: black 2x1 bricks on the base in front of the chest
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (1, 1, 1 / 3), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (3, 1, 1 / 3), name="paw_right")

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

    tests.check("orange body-dominant build", orange >= 12, f"{orange} orange parts")
    tests.check("white chest and snout", white >= 5, f"{white} white parts")
    tests.check("black paws and nose", black == 3, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("tan ground base", tan == 1, f"{tan} tan parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("chunky 20+ part build", build.brick_count >= 20, f"{build.brick_count} parts")
    return tests.report()
