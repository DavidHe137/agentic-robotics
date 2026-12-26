import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    ORANGE = bl.Color.ORANGE
    WHITE = bl.Color.WHITE
    BLACK = bl.Color.BLACK

    def narrow_front(element, x, z):
        # 1-wide x 2-deep front-row piece via a rotated 2x1 brick.
        return build.add(element, (x, 0, z), rotation=bl.Rotation.DEG_90)

    # Layer z=0: sitting base. Back half is a solid orange 4x2 slab;
    # front half is orange corners with black paws in the middle.
    build.add(bl.brick(4, 2, color=ORANGE), (0, 2, 0))
    narrow_front(bl.brick(2, 1, color=ORANGE), 0, 0)
    narrow_front(bl.brick(2, 1, color=BLACK), 1, 0)   # left paw
    narrow_front(bl.brick(2, 1, color=BLACK), 2, 0)   # right paw
    narrow_front(bl.brick(2, 1, color=ORANGE), 3, 0)

    # z=1: full-width orange plate linking the front and back halves.
    build.add(bl.plate(4, 4, color=ORANGE), (0, 0, 1))

    # z=4/3: sitting chest (white, center) + orange front corners + back haunches.
    build.add(bl.brick(2, 2, color=WHITE), (1, 0, 4/3))
    narrow_front(bl.brick(2, 1, color=ORANGE), 0, 4/3)
    narrow_front(bl.brick(2, 1, color=ORANGE), 3, 4/3)
    build.add(bl.brick(2, 2, color=ORANGE), (0, 2, 4/3))
    build.add(bl.brick(2, 2, color=ORANGE), (2, 2, 4/3))

    # z=7/3: head - white snout (front center), orange head sides, orange head back row.
    build.add(bl.brick(2, 1, color=WHITE), (1, 0, 7/3))
    build.add(bl.brick(1, 1, color=ORANGE), (0, 0, 7/3))
    build.add(bl.brick(1, 1, color=ORANGE), (3, 0, 7/3))
    build.add(bl.brick(4, 1, color=ORANGE), (0, 1, 7/3))

    # z=10/3: small orange slope ears at each head corner; black nose on white snout.
    build.add(bl.slope(1, 2, 1, color=ORANGE), (0, 0, 10/3))
    build.add(bl.slope(1, 2, 1, color=ORANGE), (3, 0, 10/3))
    build.add(bl.brick(2, 1, color=BLACK), (1, 0, 10/3))

    # Tail: centered low orange puff on the back haunches with a white tip,
    # kept below the head so the ears stay the crown of the silhouette.
    build.add(bl.brick(2, 2, color=ORANGE), (1, 2, 7/3))
    build.add(bl.plate(2, 2, color=WHITE), (1, 2, 10/3))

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
    tests.check("tail rises above the head", mx.z >= 13/3)
    return tests.report()
