import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    build.add(bl.Element("11089", bl.Color.RED), bl.Position(0, 0, 0))
    build.add(bl.Element("32506", bl.Color.RED), bl.Position(6, -1, 0))
    build.add(bl.Element("16770", bl.Color.RED), bl.Position(11, -1, 0))
    build.add(bl.Element("92220", bl.Color.RED), bl.Position(16, -1, 0))
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    return tests.report()
