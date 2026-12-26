import bricklayer as bl

from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    wheel = bl.Element("3482c01", bl.Color.BLACK)
    build.add_raw(wheel, bl.Pose(bl.Mat3.IDENTITY, bl.Position(0, 0, 1.292)), name="wheel")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    return tests.report()
