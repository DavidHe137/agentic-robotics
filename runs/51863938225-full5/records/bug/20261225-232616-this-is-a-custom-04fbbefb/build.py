import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    body = build.add(bl.Element("30169", bl.Color.BLUE), name="body")
    bar = body.find_connector("bar")
    for pid, col in [("92220", bl.Color.MAGENTA), ("16770", bl.Color.MAGENTA)]:
        try:
            c = build.connect(bl.Element(pid, col), bl.Element(pid, col).find_connector("clip"), to=bar)
            print(pid, "OK", c.bounding_box)
        except Exception as e:
            print(pid, "ERR", e)
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
