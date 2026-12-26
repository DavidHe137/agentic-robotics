import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    base = build.add(bl.brick(2, 2, color=bl.Color.ORANGE), (0, 0, 0))
    cone = build.stack(bl.Element('4589', bl.Color.TRANS_ORANGE), on=base)
    flame = bl.Element('69858', bl.Color.TRANS_YELLOW)
    build.connect(flame, flame.find_connector('post'), to=cone.find_connector('open_stud'))
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    return tests.report()
