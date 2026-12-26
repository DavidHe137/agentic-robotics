import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    base = build.add(bl.plate(4, 4, bl.Color.GREEN), (0, 0, 0), name="base")
    f = build.stack(bl.Element("3742", bl.Color.WHITE), on=base, offset=(1, 1, 0), name="flower")
    st = build.stack(bl.Element("3741a", bl.Color.WHITE), on=base, offset=(1, 2, 0), name="stem")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
