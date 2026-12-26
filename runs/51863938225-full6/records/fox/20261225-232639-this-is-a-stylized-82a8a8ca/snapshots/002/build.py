import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    ORANGE = bl.Color.ORANGE
    WHITE = bl.Color.WHITE
    BLACK = bl.Color.BLACK

    def narrow_front(element, x, z, rotation=bl.Rotation.DEG_90):
        # 1-wide x 2-deep front-row piece via a rotated 2x1 brick.
        return build.add(element, (x, 0, z), rotation=rotation)

    # Layer z=0: sitting base. Front row corners orange, black front paws (x=1,2). Back full 4x2.
    build.add(bl.brick(4, 2, color=ORANGE), (0, 2, 0))
    narrow_front(bl.brick(2, 1, color=ORANGE), 0, 0)
    narrow_front(bl.brick(2, 1, color=BLACK), 1, 0)   # left paw
    narrow_front(bl.brick(2, 1, color=BLACK), 2, 0)   # right paw
    narrow_front(bl.brick(2, 1, color=ORANGE), 3, 0)

    # Layer z=1: full 4x4 orange body.
    build.add(bl.brick(4, 2, color=ORANGE), (0, 0, 1))
    build.add(bl.brick(4, 2, color=ORANGE), (0, 2, 1))

    # Layer z=2: sitting chest (white, center) + orange front corners + back haunches.
    build.add(bl.brick(2, 2, color=WHITE), (1, 0, 2))
    narrow_front(bl.brick(2, 1, color=ORANGE), 0, 2)
    narrow_front(bl.brick(2, 1, color=ORANGE), 3, 2)
    build.add(bl.brick(2, 2, color=ORANGE), (0, 2, 2))
    build.add(bl.brick(2, 2, color=ORANGE), (2, 2, 2))

    # Layer z=3: head - white snout (front center), orange head sides, orange head back row.
    build.add(bl.brick(2, 1, color=WHITE), (1, 0, 3))
    build.add(bl.brick(1, 1, color=ORANGE), (0, 0, 3))
    build.add(bl.brick(1, 1, color=ORANGE), (3, 0, 3))
    build.add(bl.brick(4, 1, color=ORANGE), (0, 1, 3))

    # Layer z=4: small orange slope ears at each head corner; black nose on white snout.
    build.add(bl.slope(1, 2, 1, color=ORANGE), (0, 0, 4))
    build.add(bl.slope(1, 2, 1, color=ORANGE), (3, 0, 4))
    build.add(bl.brick(2, 1, color=BLACK), (1, 0, 4))

    # Tail: centered orange puff rising from the back haunches with a white tip.
    build.add(bl.brick(2, 2, color=ORANGE), (1, 2, 3))
    build.add(bl.brick(2, 2, color=ORANGE), (1, 2, 4))
    build.add(bl.plate(2, 2, color=WHITE), (1, 2, 5))

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # Measurable fox-specific requirements.
    tests.check("at least 20 parts", build.brick_count >= 20)
    orange = sum(v for e, v in build.list_elements().items() if e.color == bl.Color.ORANGE)
    white = sum(v for e, v in build.list_elements().items() if e.color == bl.Color.WHITE)
    black = sum(v for e, v in build.list_elements().items() if e.color == bl.Color.BLACK)
    tests.check("orange is the dominant accent color", orange > white + black)
    tests.check("white chest and snout present", white >= 3)
    tests.check("black paws and nose present", black >= 3)

    ears = sum(v for e, v in build.list_elements().items() if e.spec.ldraw_id.startswith(("3034", "3039", "3040", "54200", "15672", "85984")))
    tests.check("ears include small orange slopes", ears >= 2)

    mn, mx = build.bounding_box
    tests.check("sits as a 4-stud-wide fox", (mx.x - mn.x) >= 4 and (mx.y - mn.y) >= 4)
    return tests.report()
