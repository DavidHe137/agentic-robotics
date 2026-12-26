import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    DARK = bl.Color.DARK_BLUISH_GRAY
    LIGHT = bl.Color.LIGHT_BLUISH_GRAY
    WHITE = bl.Color.WHITE

    # Feet (light grey)
    build.add(bl.brick(2, 1, 1, color=LIGHT), bl.Position(0, 0, 0), name="foot_l")
    build.add(bl.brick(2, 1, 1, color=LIGHT), bl.Position(2, 0, 0), name="foot_r")

    # Torso (dark grey)
    build.add(bl.brick(4, 2, 1, color=DARK), bl.Position(0, 1, 0), name="torso_b")
    build.add(bl.brick(4, 2, 1, color=DARK), bl.Position(0, 1, 1), name="torso_t")

    # Chest strips (light grey) flanking the head
    build.add(bl.plate(2, 1, color=LIGHT), bl.Position(0, 1, 2), bl.Rotation.DEG_90, name="chest_l")
    build.add(bl.plate(2, 1, color=LIGHT), bl.Position(3, 1, 2), bl.Rotation.DEG_90, name="chest_r")

    # Head (dark grey)
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 1, 2), name="head_b")
    build.add(bl.brick(2, 2, 1, color=DARK), bl.Position(1, 1, 3), name="head_t")

    # Ears: dark grey with light grey tip
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(1, 2, 4), name="ear_l")
    build.add(bl.brick(1, 1, 1, color=LIGHT), bl.Position(1, 2, 5), name="ear_l_tip")
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(2, 2, 4), name="ear_r")
    build.add(bl.brick(1, 1, 1, color=LIGHT), bl.Position(2, 2, 5), name="ear_r_tip")

    # Prominent white eyes (1x1 round studs on the head's front top corners)
    build.add(bl.Element("3062b", WHITE), bl.Position(1, 1, 4), name="eye_l")
    build.add(bl.Element("3062b", WHITE), bl.Position(2, 1, 4), name="eye_r")

    # Bushy tail (dark grey round column, light grey tip)
    build.add(bl.Element("3941", DARK), bl.Position(1, 3, 0), name="tail_b")
    build.add(bl.Element("3941", DARK), bl.Position(1, 3, 1), name="tail_m")
    build.add(bl.Element("3941", DARK), bl.Position(1, 3, 2), name="tail_t")
    build.add(bl.Element("3941", LIGHT), bl.Position(1, 3, 3), name="tail_tip")
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 3, 4), name="tail_fluff")

    # Paws (dark grey) in the front row above the feet
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(1, 0, 1), name="paw_l")
    build.add(bl.brick(1, 1, 1, color=DARK), bl.Position(2, 0, 1), name="paw_r")

    # Two small round objects held in the paws (light grey)
    build.add(bl.Element("3062b", LIGHT), bl.Position(1, 0, 2), name="object_l")
    build.add(bl.Element("3062b", LIGHT), bl.Position(2, 0, 2), name="object_r")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("has prominent white eyes", sum(1 for e in build.list_elements() if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.WHITE) == 2)
    tests.check("holds two round objects", sum(1 for e in build.list_elements() if e.spec.name.startswith("Brick  1 x  1 Round") and e.color == bl.Color.LIGHT_BLUISH_GRAY) >= 2)
    return tests.report()
