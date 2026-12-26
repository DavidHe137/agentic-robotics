import bricklayer as bl
from brickwright import TestContext

WHITE = bl.Color.WHITE
YELLOW = bl.Color.YELLOW
TRANS_YELLOW = bl.Color.TRANS_YELLOW


def create_build():
    build = bl.LegoBuild()
    stand = build.add(bl.plate(6,2, color=WHITE), position=(0,0,0), name="stand")
    base = build.add(bl.plate(2,2, color=WHITE), position=(1,-1,0.333), name="lamp_base")
    hbase = build.add(bl.Element("3937", WHITE), position=(1,-1,0.667), name="hinge_base")
    cap = build.connect(
        bl.Element("3938", WHITE), "hinge_12_in",
        to=hbase.find_connector("hinge_12_on"),
        mounting=bl.Mounting(angle=45), name="hinge_cap",
    )
    arm_el = bl.plate(2,2, color=WHITE)
    ants = arm_el.find_connectors("antistud")
    src = [c for c in ants if c.position.y < 0][0]  # front-left antistud
    arm = build.connect(
        arm_el, src,
        to=cap.find_connector("open_stud", toward=bl.Direction.LEFT),
        mounting=bl.Mounting(angle=180), name="arm",
    )
    # cone head
    cone_el = bl.Element("98100", WHITE)
    cone_ants = cone_el.find_connectors("antistud")
    cone_src = [c for c in cone_ants if c.position.x < 0 and c.position.y < 0][0]
    cone = build.connect(
        cone_el, cone_src,
        to=arm.find_connector("stud", toward=bl.Direction.FRONT),
        mounting=bl.Mounting(angle=180), name="cone",
    )
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    return tests.report()
