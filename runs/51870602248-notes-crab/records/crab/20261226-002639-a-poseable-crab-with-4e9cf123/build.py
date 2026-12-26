import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    red = bl.Color.RED
    orange = bl.Color.ORANGE
    eye_white = bl.Color.WHITE

    # ---- base plate ----
    plate = bl.plate(8, 8, color=red)
    build.add(plate, (-4, -4, 0), bl.Rotation.DEG_0,
              anchor=bl.Anchor.FRONT_RIGHT, name="base")

    # ---- hump ----
    hump = bl.brick(4, 2, color=red)
    build.add(hump, (-2, -1, 1 / 3), bl.Rotation.DEG_0,
              anchor=bl.Anchor.FRONT_RIGHT, name="hump")

    # ---- legs: 4 rows per side ----
    rows = [-2.0, -0.5, 1.0, 2.5]
    base_el = bl.Element("3831", red)
    top_el = bl.Element("3830", red)
    beam_el = bl.Element("32316", orange)

    for i, row in enumerate(rows):
        # LEFT leg (+x side)
        lbase = build.add_raw(
            base_el,
            bl.Pose(rotation=bl.Rotation.DEG_0.matrix,
                    translation=bl.Position(3.25, row - 0.25, 1 / 3)),
            name=f"legL_{i}_base")
        ltop = build.connect(
            top_el, "hinge_34_in",
            to=lbase.find_connector("hinge_34_on"),
            motion=bl.MotionRange(bl.Revolute(-30), bl.Revolute(30)),
            name=f"legL_{i}_top")
        build.stack(beam_el, on=ltop, rotation=bl.Rotation.DEG_270,
                    anchor=bl.Anchor.FRONT_RIGHT,
                    target_anchor=bl.Anchor.FRONT_RIGHT,
                    name=f"legL_{i}_beam")

        # RIGHT leg (-x side)
        rbase = build.add_raw(
            base_el,
            bl.Pose(rotation=bl.Rotation.DEG_180.matrix,
                    translation=bl.Position(-3.25, row + 0.25, 1 / 3)),
            name=f"legR_{i}_base")
        rtop = build.connect(
            top_el, "hinge_34_in",
            to=rbase.find_connector("hinge_34_on"),
            motion=bl.MotionRange(bl.Revolute(-30), bl.Revolute(30)),
            name=f"legR_{i}_top")
        build.stack(beam_el, on=rtop, rotation=bl.Rotation.DEG_270,
                    anchor=bl.Anchor.FRONT_LEFT,
                    target_anchor=bl.Anchor.BACK_LEFT,
                    name=f"legR_{i}_beam")

    # ---- eyestalks ----
    stalk_el = bl.brick(1, 1, 3, color=red)
    build.add(stalk_el, (-1, 0, 4 / 3), bl.Rotation.DEG_0,
              anchor=bl.Anchor.FRONT_RIGHT, name="stalkL")
    build.add(stalk_el, (0, 0, 4 / 3), bl.Rotation.DEG_0,
              anchor=bl.Anchor.FRONT_RIGHT, name="stalkR")

    # ---- eyes (set on top of stalks) ----
    eye_el = bl.Element("3005pe1", eye_white)
    build.stack(eye_el, on="stalkL", rotation=bl.Rotation.DEG_0,
                anchor=bl.Anchor.FRONT_RIGHT, target_anchor=bl.Anchor.FRONT_RIGHT,
                name="eyeL")
    build.stack(eye_el, on="stalkR", rotation=bl.Rotation.DEG_0,
                anchor=bl.Anchor.FRONT_RIGHT, target_anchor=bl.Anchor.FRONT_RIGHT,
                name="eyeR")

    # ---- claws ----
    claw_el = bl.Element("4083", red)
    clawL = build.add(claw_el, (0, -4, 1 / 3), bl.Rotation.DEG_0,
                      anchor=bl.Anchor.FRONT_RIGHT, name="clawL")
    clawR = build.add(claw_el, (-4, -4, 1 / 3), bl.Rotation.DEG_0,
                      anchor=bl.Anchor.FRONT_RIGHT, name="clawR")

    # ---- claw fingers (opening) ----
    finger_el = bl.Element("16770", red)
    for side, claw in (("L", clawL), ("R", clawR)):
        bar_pos = claw.find_connector("bar", toward=bl.Position(2 if side == "L" else -2, -3.5, 0.833))
        for j, off in enumerate((-0.4, 0.4)):
            build.connect(
                finger_el, "clip",
                to=bar_pos,
                mounting=bl.Mounting(angle=-10, offset=off),
                motion=bl.MotionRange(bl.Cylindrical(angle=-25), bl.Cylindrical(angle=5)),
                name=f"claw{side}_finger{'AB'[j]}")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    joints = build.joints
    revolute = [j for j in joints if j.kind == bl.JointKind.REVOLUTE]
    cylindrical = [j for j in joints if j.kind == bl.JointKind.CYLINDRICAL]
    tests.check("8 revolute leg joints", len(revolute) == 8,
                f"found {len(revolute)}")
    tests.check("4 cylindrical claw finger joints", len(cylindrical) == 4,
                f"found {len(cylindrical)}")

    dims = build.bounding_box
    tests.check("crab spans wider than tall body",
                (dims[1].x - dims[0].x) > 4,
                f"width={dims[1].x - dims[0].x:.2f}")
    return tests.report()
