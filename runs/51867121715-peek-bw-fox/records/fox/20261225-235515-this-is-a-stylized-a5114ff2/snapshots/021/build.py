import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Tan 8x8 ground base
    build.add(bl.plate(8, 8, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Tail sweeping along the +x (viewer-left) side: chunky at the back,
    # tapering to a white tip at the front
    for z in (1 / 3, 2 / 3, 1):
        build.add(bl.plate(3, 3, color=bl.Color.ORANGE), (5, 3, z), name=f"tail_mass_{z}")
    for z in (1 / 3, 2 / 3):
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (5, 1, z), name=f"tail_mid_{z}")
    for z in (1 / 3, 2 / 3):
        build.add(bl.plate(2, 1, color=bl.Color.WHITE), (5, 0, z), name=f"tail_tip_{z}")

    # Spine (orange): 4-wide at the base, tapering to 3-wide toward the head
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (1, 3, 1 / 3), name="spine_0")
    build.add(bl.brick(4, 1, color=bl.Color.ORANGE), (1, 3, 4 / 3), name="spine_1")
    build.add(bl.brick(4, 1, color=bl.Color.ORANGE), (1, 3, 7 / 3), name="spine_2")
    build.add(bl.brick(3, 2, color=bl.Color.ORANGE), (1, 3, 10 / 3), name="spine_3")
    build.add(bl.brick(3, 2, color=bl.Color.ORANGE), (1, 3, 13 / 3), name="spine_4")
    build.add(bl.brick(3, 2, color=bl.Color.ORANGE), (1, 3, 16 / 3), name="head_crown")

    # Chest (white): 4-wide at the base, tapering to 2-wide toward the snout
    build.add(bl.brick(4, 1, color=bl.Color.WHITE), (1, 2, 1 / 3), name="chest_0")
    build.add(bl.brick(4, 1, color=bl.Color.WHITE), (1, 2, 4 / 3), name="chest_1")
    build.add(bl.brick(3, 1, color=bl.Color.WHITE), (1, 2, 7 / 3), name="chest_2")
    build.add(bl.brick(3, 1, color=bl.Color.WHITE), (1, 2, 10 / 3), name="chest_3")
    build.add(bl.brick(3, 1, color=bl.Color.WHITE), (1, 2, 13 / 3), name="muzzle")
    build.add(bl.brick(2, 1, color=bl.Color.WHITE), (1, 2, 16 / 3), name="snout")

    # Nose: black 2x1 on the snout
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (1, 2, 19 / 3), name="nose")

    # Ears: small orange 45-degree slope wedges on the head corners,
    # high edge toward the front so they read as pointed fox ears
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (1, 3, 19 / 3), rotation=bl.Rotation.DEG_180, name="ear_left")
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (3, 3, 19 / 3), rotation=bl.Rotation.DEG_180, name="ear_right")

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
    tests.check("white chest and snout", white >= 6, f"{white} white parts")
    tests.check("black paws and nose", black == 3, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("tan ground base", tan == 1, f"{tan} tan parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("chunky 20+ part build", build.brick_count >= 20, f"{build.brick_count} parts")
    return tests.report()
