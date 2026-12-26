import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    ORANGE = bl.Color.ORANGE
    WHITE = bl.Color.WHITE
    BLACK = bl.Color.BLACK

    def pillar(element, x, y, z):
        # 1-wide x 2-deep column via a rotated 2x1 brick.
        return build.add(element, (x, y, z), rotation=bl.Rotation.DEG_90)

    # z=0: sitting base. Back is a 3x2 orange haunch slab; the front row is
    # orange corners with two black paws in the middle. Tail wraps down the
    # right side, orange strip along the full depth.
    build.add(bl.brick(3, 2, color=ORANGE), (0, 2, 0))
    pillar(bl.brick(2, 1, color=ORANGE), 0, 0, 0)
    pillar(bl.brick(2, 1, color=BLACK), 1, 0, 0)   # left paw
    pillar(bl.brick(2, 1, color=BLACK), 2, 0, 0)   # right paw
    pillar(bl.brick(2, 1, color=ORANGE), 3, 0, 0)
    build.add(bl.brick(4, 1, color=ORANGE), (4, 0, 0), rotation=bl.Rotation.DEG_90)  # tail

    # z=1: linking plate across the body AND the tail column. Two 3x2
    # plates cover x 0..3; two 2x2 plates cover x 3..5. The front-right 2x2
    # plate mates with the orange corner column x 3..4 and the tail x 4..5,
    # tying the tail into the body's connection graph.
    build.add(bl.plate(3, 2, color=ORANGE), (0, 0, 1))
    build.add(bl.plate(3, 2, color=ORANGE), (0, 2, 1))
    build.add(bl.plate(2, 2, color=ORANGE), (3, 0, 1))
    build.add(bl.plate(2, 2, color=ORANGE), (3, 2, 1))

    # z=4/3: white chest rises center-front; orange haunch columns on each
    # side; back haunch continues.
    build.add(bl.brick(2, 2, color=WHITE), (1, 0, 4 / 3))
    pillar(bl.brick(2, 1, color=ORANGE), 0, 0, 4 / 3)
    pillar(bl.brick(2, 1, color=ORANGE), 3, 0, 4 / 3)
    build.add(bl.brick(3, 2, color=ORANGE), (0, 2, 4 / 3))

    # z=7/3: chest tapers lower; tail tip wraps to the front-right.
    build.add(bl.brick(2, 2, color=WHITE), (1, 0, 7 / 3))
    pillar(bl.brick(2, 1, color=ORANGE), 0, 0, 7 / 3)
    pillar(bl.brick(2, 1, color=ORANGE), 3, 0, 7 / 3)
    build.add(bl.plate(2, 1, color=WHITE), (4, 0, 4 / 3), rotation=bl.Rotation.DEG_90)  # white tail tip band

    # z=10/3: head - white snout center front, orange sides, orange back row.
    build.add(bl.brick(2, 1, color=WHITE), (1, 0, 10 / 3))
    build.add(bl.brick(1, 1, color=ORANGE), (0, 0, 10 / 3))
    build.add(bl.brick(1, 1, color=ORANGE), (3, 0, 10 / 3))
    build.add(bl.brick(4, 1, color=ORANGE), (0, 1, 10 / 3))

    # z=13/3: orange slope ears at the head corners + black nose on the snout.
    build.add(bl.slope(1, 2, 1, color=ORANGE), (0, 0, 13 / 3), rotation=bl.Rotation.DEG_180)
    build.add(bl.slope(1, 2, 1, color=ORANGE), (3, 0, 13 / 3), rotation=bl.Rotation.DEG_180)
    build.add(bl.brick(2, 1, color=BLACK), (1, 0, 13 / 3))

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
    tests.check("ear tips reach the top of the build", mx.z >= 16 / 3 - 0.01)
    return tests.report()
