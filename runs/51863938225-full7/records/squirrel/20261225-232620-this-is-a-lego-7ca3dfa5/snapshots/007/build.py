import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    DARK = bl.Color.DARK_BLUISH_GRAY
    LIGHT = bl.Color.LIGHT_BLUISH_GRAY
    WHITE = bl.Color.WHITE

    # Light grey base: two 4x2 bricks = 4x4 footprint (feet / haunches)
    build.add(bl.brick(4, 2, 1, color=LIGHT), bl.Position(0, 0, 0), name="feet")
    build.add(bl.brick(4, 2, 1, color=LIGHT), bl.Position(0, 2, 0), name="feet_back")

    # Front legs / paws base extending forward (light grey)
    build.add(bl.brick(2, 1, 1, color=LIGHT), bl.Position(1, -1, 0), name="legs")

    # Dark grey torso (4 wide, front half of the base)
    build.add(bl.brick(4, 2, 1, color=DARK), bl.Position(0, 0, 1), name="torso")

    # Dark grey waist (centered 2x2)
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 0, 2), name="waist")

    # Head (2x2, two bricks)
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 0, 3), name="head_b")
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 0, 4), name="head_t")

    # White round eyes on the front-top corners of the head
    build.add(bl.Element("3062b", WHITE), bl.Position(1, 0, 5), name="eye_l")
    build.add(bl.Element("3062b", WHITE), bl.Position(2, 0, 5), name="eye_r")

    # Pointy dark ears on the back-top corners of the head
    build.add(bl.Element("4589", DARK), bl.Position(1, 1, 5), name="ear_l")
    build.add(bl.Element("4589", DARK), bl.Position(2, 1, 5), name="ear_r")

    # Paws (dark grey 1x1) in front row, sitting on the legs
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(1, -1, 1), name="paw_l")
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(2, -1, 1), name="paw_r")

    # Two small round objects held in the paws (light grey)
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, -1, 2), name="object_l")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, -1, 2), name="object_r")

    # Large bushy tail: dark grey 2x2 rounds rising behind the head
    build.add(bl.Element("3941", DARK), bl.Position(1, 2, 1), name="tail_b")
    build.add(bl.Element("3941", DARK), bl.Position(1, 2, 2), name="tail_low")
    build.add(bl.Element("3941", DARK), bl.Position(1, 2, 3), name="tail_mid")
    build.add(bl.Element("3941", LIGHT), bl.Position(1, 2, 4), name="tail_tip")

    # Light grey fluff puffs spreading over the top of the tail
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 2, 5), name="tail_fluff_l")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, 2, 5), name="tail_fluff_r")
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 3, 5), name="tail_fluff_bl")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, 3, 5), name="tail_fluff_br")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check(
        "has prominent white eyes",
        sum(n for e, n in build.list_elements().items()
            if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.WHITE) == 2,
    )
    tests.check(
        "holds two round objects",
        sum(n for e, n in build.list_elements().items()
            if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.LIGHT_BLUISH_GRAY) >= 2,
    )
    tests.check(
        "has bushy tail",
        build.named("tail_tip") is not None
        and sum(n for e, n in build.list_elements().items()
                if e.spec.name.startswith("Brick  2 x  2 Round")) >= 3,
    )
    tests.check(
        "has two ears",
        sum(n for e, n in build.list_elements().items()
            if e.spec.name.startswith("Cone")) >= 2,
    )
    return tests.report()
