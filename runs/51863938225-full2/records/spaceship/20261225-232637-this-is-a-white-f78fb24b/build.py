import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    build.add(bl.Element("41883", bl.Color.TRANS_LIGHT_BLUE), bl.Position(-2, -3, 0), name="a")
    build.add(bl.Element("30083", bl.Color.TRANS_LIGHT_BLUE), bl.Position(-3, -3, 0), name="b")
    build.add(bl.Element("2418b", bl.Color.TRANS_LIGHT_BLUE), bl.Position(-3, -3, 0), name="c")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    return tests.report()
