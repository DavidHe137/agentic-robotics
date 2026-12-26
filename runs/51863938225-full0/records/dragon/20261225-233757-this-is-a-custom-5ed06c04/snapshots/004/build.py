import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    orange = bl.Color.ORANGE
    dark = bl.Color.DARK_ORANGE
    bone = bl.Color.TAN
    amber = bl.Color.TRANS_ORANGE

    # Feet / legs (4 corners, 2 bricks tall)
    for fx, fy in [(0, 0), (6, 0), (0, 5), (6, 5)]:
        build.add(bl.brick(2, 2, color=dark), (fx, fy, 0))
        build.add(bl.brick(2, 2, color=dark), (fx, fy, 1))

    # Main body (solid block)
    build.add(bl.fill_box((0, 0, 2), (8, 7, 5), orange), (0, 0, 2))

    # Head block on front-center top of body
    build.add(bl.brick(4, 2, color=orange), (2, 0, 5))
    build.add(bl.brick(4, 2, color=orange), (2, 0, 6))

    # Amber eyes (front corners of head top)
    build.add(bl.brick(1, 1, color=amber), (2, 0, 7))
    build.add(bl.brick(1, 1, color=amber), (5, 0, 7))

    # Bone horns (back corners of head top)
    build.add(bl.Element('4589', bone), (2, 1, 7))
    build.add(bl.Element('4589', bone), (5, 1, 7))

    # Dorsal spikes flanking the head
    for sx, sy in [(0, 1), (0, 3), (7, 1), (7, 3)]:
        build.add(bl.Element('4589', dark), (sx, sy, 5))

    # Spine spikes trailing off the head toward the tail
    for sy in (3, 4):
        build.add(bl.Element('4589', dark), (3, sy, 5))

    # Tail rising off the rear of the body (3 stud-stepped 2x2 segments)
    seg1 = build.add(bl.brick(2, 2, color=orange), (3, 5, 5))
    seg2 = build.add(bl.brick(2, 2, color=orange), (3, 6, 6))
    seg3 = build.add(bl.brick(2, 2, color=orange), (3, 7, 7))

    # Translucent nozzle cone + flame at the tail tip
    cone = build.add(bl.Element('4589', bl.Color.TRANS_ORANGE), (3, 8, 8))
    flame = bl.Element('18395', bl.Color.TRANS_YELLOW)
    build.connect(flame, flame.find_connector('post'), to=cone.find_connector('open_stud'))

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = build.list_elements()
    flame_count = sum(q for e, q in elements.items() if e.ldraw_id == '18395')
    tests.check("rear translucent flame present", flame_count >= 1, f"flames={flame_count}")

    amber_count = sum(
        q for e, q in elements.items() if e.color == bl.Color.TRANS_ORANGE and e.ldraw_id == '3005'
    )
    tests.check("amber 1x1 eyes on head", amber_count >= 2, f"amber 1x1={amber_count}")

    orange_count = sum(q for e, q in elements.items() if e.color == bl.Color.ORANGE)
    tests.check("orange body present", orange_count >= 20, f"orange parts={orange_count}")

    tests.check("tall stylized creature", build.bounding_box[1].z - build.bounding_box[0].z >= 8,
                f"height={build.bounding_box[1].z - build.bounding_box[0].z:.2f}")

    tests.check("tail runs past the body rear", build.bounding_box[1].y >= 8,
                f"depth={build.bounding_box[1].y:.1f}")

    return tests.report()
