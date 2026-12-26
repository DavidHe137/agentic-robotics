import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    DARK = bl.Color.DARK_BLUISH_GRAY
    LIGHT = bl.Color.LIGHT_BLUISH_GRAY
    WHITE = bl.Color.WHITE

    # Feet / base (light grey), front row
    build.add(bl.brick(4, 2, 1, color=LIGHT), bl.Position(0, 0, 0), name="feet")

    # Torso (dark grey): two stacked 4x2 bricks behind/above the feet
    build.add(bl.brick(4, 2, 1, color=DARK), bl.Position(0, 1, 1), name="torso_b")
    build.add(bl.brick(4, 2, 1, color=DARK), bl.Position(0, 1, 2), name="torso_t")

    # Paws (dark grey) in the front row, in front of the torso
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(1, 0, 1), name="paw_l")
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(2, 0, 1), name="paw_r")

    # Two small round objects held in the paws (light grey)
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 0, 2), name="object_l")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, 0, 2), name="object_r")

    # Head (dark grey), front half of the torso
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 0, 3), name="head_b")
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 0, 4), name="head_t")

    # Prominent white eyes on the front top corners of the head
    build.add(bl.Element("3062b", WHITE), bl.Position(1, 0, 5), name="eye_l")
    build.add(bl.Element("3062b", WHITE), bl.Position(2, 0, 5), name="eye_r")

    # Ears: dark grey with light grey tips on the back top corners of the head
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(1, 1, 5), name="ear_l")
    build.add(bl.brick(1, 1, 1, color=LIGHT), bl.Position(1, 1, 6), name="ear_l_tip")
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(2, 1, 5), name="ear_r")
    build.add(bl.brick(1, 1, 1, color=LIGHT), bl.Position(2, 1, 6), name="ear_r_tip")

    # Bushy tail (dark grey round column rising behind the head, light grey tip + fluff)
    build.add(bl.Element("3941", DARK), bl.Position(1, 2, 3), name="tail_b")
    build.add(bl.Element("3941", DARK), bl.Position(1, 2, 4), name="tail_m")
    build.add(bl.Element("3941", LIGHT), bl.Position(1, 2, 5), name="tail_tip")
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 2, 6), name="tail_fluff_l")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, 2, 6), name="tail_fluff_r")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("has prominent white eyes", sum(n for e, n in build.list_elements().items() if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.WHITE) == 2)
    tests.check("holds two round objects", sum(n for e, n in build.list_elements().items() if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.LIGHT_BLUISH_GRAY) >= 2)
    tests.check("has bushy tail", build.named("tail_tip") is not None and sum(n for e, n in build.list_elements().items() if e.spec.name.startswith("Brick  2 x  2 Round")) >= 3)
    return tests.report()
