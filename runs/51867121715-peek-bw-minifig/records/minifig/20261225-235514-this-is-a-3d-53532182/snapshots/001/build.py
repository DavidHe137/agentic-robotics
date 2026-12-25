import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    fig = bl.minifig(
        head_id="3626bp01",
        headwear_id="93219",
        headwear_color=bl.Color.RED,
        torso_id="973",
        skin_color=bl.Color.YELLOW,
        torso_color=bl.Color.WHITE,
        leg_color=bl.Color.BLUE,
    )
    build.add(fig, name="minifig")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = list(build.list_elements().elements())

    def has(part_id, color):
        return any(e.ldraw_id == part_id and e.color == color for e in elements)

    tests.check("red baseball cap present", has("93219", bl.Color.RED))
    tests.check("yellow head present", has("3626bp01", bl.Color.YELLOW))
    tests.check("two yellow hands present", sum(
        1 for e in elements if e.ldraw_id == "3820" and e.color == bl.Color.YELLOW
    ) == 2)
    tests.check("plain white torso present", has("973", bl.Color.WHITE))
    tests.check("blue legs present", sum(
        1 for e in elements if e.ldraw_id in ("3815b", "3816c", "3817c")
        and e.color == bl.Color.BLUE
    ) == 3)
    tests.check("single connected minifigure (>= 8 parts)", build.brick_count >= 8)
    return tests.report()
