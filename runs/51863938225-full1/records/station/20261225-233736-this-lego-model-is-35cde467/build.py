import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    door = bl.door(4, 1, 6, bl.DoorVariant.SOLID, door_color=bl.Color.YELLOW, frame_color=bl.Color.WHITE)
    build.add(door, (0, 0, 0))
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
