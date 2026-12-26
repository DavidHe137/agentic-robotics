import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    orange = bl.Color.ORANGE
    dark = bl.Color.DARK_ORANGE
    bone = bl.Color.TAN
    amber = bl.Color.TRANS_ORANGE

    # Feet / legs (4 corners)
    for fx, fy in [(0, 0), (6, 0), (0, 5), (6, 5)]:
        build.add(bl.brick(2, 2, color=dark), (fx, fy, 0))

    # Main body (solid block)
    build.add(bl.fill_box((0, 0, 1), (8, 7, 4), orange), (0, 0, 1))

    # Head block on front-center top of body
    build.add(bl.brick(4, 2, color=orange), (2, 1, 4))
    build.add(bl.brick(4, 2, color=orange), (2, 1, 5))

    # Amber eyes (front corners of head top)
    build.add(bl.brick(1, 1, color=amber), (2, 1, 6))
    build.add(bl.brick(1, 1, color=amber), (5, 1, 6))

    # Bone horns (back corners of head top)
    build.add(bl.Element('4589', bone), (2, 2, 6))
    build.add(bl.Element('4589', bone), (5, 2, 6))

    # Dorsal spikes flanking the head
    for sx, sy in [(0, 1), (0, 3), (7, 1), (7, 3)]:
        build.add(bl.Element('4589', dark), (sx, sy, 4))

    # Tail rising off the rear of the body (3 stud-stepped 2x2 segments)
    seg1 = build.add(bl.brick(2, 2, color=orange), (3, 4, 4))
    seg2 = build.add(bl.brick(2, 2, color=orange), (3, 5, 5))
    seg3 = build.add(bl.brick(2, 2, color=orange), (3, 6, 6))

    # Translucent nozzle cone + flame at the tail tip
    cone = build.add(bl.Element('4589', bl.Color.TRANS_ORANGE), (3, 7, 7))
    flame = bl.Element('69858', bl.Color.TRANS_YELLOW)
    build.connect(flame, flame.find_connector('post'), to=cone.find_connector('open_stud'))

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = build.list_elements()
    flame_count = sum(q for e, q in elements.items() if e.ldraw_id == '69858')
    tests.check("rear translucent flame present", flame_count >= 1, f"flames={flame_count}")

    amber_count = sum(
        q for e, q in elements.items() if e.color == bl.Color.TRANS_ORANGE and e.ldraw_id == '3005'
    )
    tests.check("amber 1x1 eyes on head", amber_count >= 2, f"amber 1x1={amber_count}")

    orange_count = sum(q for e, q in elements.items() if e.color == bl.Color.ORANGE)
    tests.check("orange body present", orange_count >= 15, f"orange parts={orange_count}")

    tests.check("tall stylized creature", build.bounding_box[1].z - build.bounding_box[0].z >= 8,
                f"height={build.bounding_box[1].z - build.bounding_box[0].z:.2f}")

    tests.check("tail runs past the body rear", build.bounding_box[1].y >= 8,
                f"depth={build.bounding_box[1].y:.1f}")

    return tests.report()
