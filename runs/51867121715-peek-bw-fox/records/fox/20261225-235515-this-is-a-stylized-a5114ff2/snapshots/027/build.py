import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    # Tan 10x8 ground base
    build.add(bl.plate(10, 8, color=bl.Color.TAN), (0, 0, 0), name="base")

    # Tail sweeping along the +x (viewer-left) side: chunky orange at the back,
    # tapering to a white tip at the front (+y toward the camera, low y)
    for z in (1 / 3, 2 / 3, 1):
        build.add(bl.plate(2, 3, color=bl.Color.ORANGE), (7, 4, z), name=f"tail_back_{z}")
        build.add(bl.plate(2, 2, color=bl.Color.ORANGE), (7, 2, z), name=f"tail_mid_{z}")
        build.add(bl.plate(2, 1, color=bl.Color.WHITE), (7, 0, z), name=f"tail_tip_{z}")

    # Sitting body: wide orange haunch at the back, white chest rising in front of it
    build.add(bl.brick(6, 2, color=bl.Color.ORANGE), (1, 3, 1 / 3), name="haunch")

    build.add(bl.brick(4, 2, color=bl.Color.WHITE), (2, 2, 4 / 3), name="chest")
    build.add(bl.brick(3, 2, color=bl.Color.WHITE), (2, 2, 7 / 3), name="neck")
    build.add(bl.brick(3, 2, color=bl.Color.ORANGE), (2, 2, 10 / 3), name="head")

    # White snout column in front of the head, black nose cap at its top
    build.add(bl.brick(2, 1, color=bl.Color.WHITE), (2, 0, 4 / 3), name="snout_lower")
    build.add(bl.brick(2, 1, color=bl.Color.WHITE), (2, 0, 7 / 3), name="snout_mid")
    build.add(bl.brick(2, 1, color=bl.Color.WHITE), (2, 0, 10 / 3), name="snout_top")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 0, 13 / 3), name="nose")

    # Black paws at the very front
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (2, 0, 1 / 3), name="paw_left")
    build.add(bl.brick(2, 1, color=bl.Color.BLACK), (5, 0, 1 / 3), name="paw_right")

    # Ears: small orange 45-degree slope wedges on the head top,
    # tall edge toward the front so they read as pointed fox ears
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (2, 2, 13 / 3), rotation=bl.Rotation.DEG_180, name="ear_left")
    build.add(bl.slope(1, 2, 1, color=bl.Color.ORANGE), (4, 2, 13 / 3), rotation=bl.Rotation.DEG_180, name="ear_right")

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

    tests.check("orange body-dominant build", orange >= 10, f"{orange} orange parts")
    tests.check("white chest and snout", white >= 6, f"{white} white parts")
    tests.check("black paws and nose", black == 3, f"{black} black parts")
    tests.check("two orange slope ears", slopes == 2, f"{slopes} slope parts")
    tests.check("tan ground base", tan == 1, f"{tan} tan parts")
    tests.check("single connected sitting fox", build.num_connected_components == 1, f"{build.num_connected_components} components")
    tests.check("chunky 20+ part build", build.brick_count >= 20, f"{build.brick_count} parts")
    return tests.report()
