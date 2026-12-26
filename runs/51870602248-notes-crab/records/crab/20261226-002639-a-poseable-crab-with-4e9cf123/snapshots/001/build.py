import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    red = bl.Color.RED
    orange = bl.Color.ORANGE

    # body plate
    plate = bl.plate(8, 8, color=red)
    build.add(plate, (1, 1, 0), bl.Rotation.DEG_0, anchor=bl.Anchor.FRONT_RIGHT, name="base")

    # one top layer brick
    top = bl.brick(4, 2, color=red)
    build.add(top, (3, 3, 1 / 3), bl.Rotation.DEG_0, anchor=bl.Anchor.FRONT_RIGHT, name="top")

    # leg 3831 base on top layer - left leg antistuds at world x 5.5,6.5, row y 3.5
    base_el = bl.Element("3831", bl.Color.RED)
    tx, ty, tz = 6.25, 3.25, 4 / 3
    base = build.add_raw(base_el, bl.Pose(
        rotation=bl.Rotation.DEG_0.matrix,
        translation=bl.Position(tx, ty, tz)), name="leg_base")

    # stack 3830 with motion
    top_el = bl.Element("3830", bl.Color.RED)
    top = build.connect(
        top_el, "hinge_34_in",
        to=base.find_connector("hinge_34_on"),
        motion=bl.MotionRange(bl.Revolute(-30), bl.Revolute(30)),
        name="leg_top")

    # stack beam on 3830
    beam_el = bl.Element("32316", orange)
    build.stack(beam_el, on=top, rotation=bl.Rotation.DEG_270,
                anchor=bl.Anchor.CENTER, target_anchor=bl.Anchor.CENTER, name="leg_beam")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
