import bricklayer as bl
from brickwright import TestContext

WHITE = bl.Color.WHITE
YELLOW = bl.Color.YELLOW
TRANS_YELLOW = bl.Color.TRANS_YELLOW


def create_build():
    build = bl.LegoBuild()

    # Base plate
    build.add(bl.plate(12, 6, WHITE), position=(-6, -5, 0), name="base")

    # Cabinet (left side)
    cup = build.add(bl.Element("837", WHITE), position=(-5, -3, 0.333), name="cabinet")

    # Yellow door, ajar, left hinge
    build.connect(
        bl.Element("838", YELLOW),
        "hinge_43_in",
        to=cup.find_connector("hinge_43_on", toward=bl.Direction.RIGHT),
        mounting=bl.Mounting(angle=40),
        name="door",
    )

    # Console (right side): solid box 4x4x2
    console = build.add(
        bl.fill_box((0, 0, 0), (4, 4, 2), WHITE),
        position=(1, -3, 0.333),
        name="console",
    )

    # Control panel on console top
    build.add(bl.Element("3068bp58", WHITE), position=(1, -2, 2.333), name="panel")

    # Articulated lamp on console right side
    build.add(bl.plate(2, 2, WHITE), position=(3, -1, 2.333), name="lamp_base")
    hbase = build.add(bl.Element("3937", WHITE), position=(3, -1, 2.667), name="hinge_base")
    cap = build.connect(
        bl.Element("3938", WHITE),
        "hinge_12_in",
        to=hbase.find_connector("hinge_12_on"),
        mounting=bl.Mounting(angle=45),
        name="hinge_cap",
    )
    # Arm: 2x2 plate attached to cap's left open_stud (tilted by hinge)
    arm_el = bl.plate(2, 2, WHITE)
    arm_conn = arm_el.find_connector("antistud", toward=bl.Position(-0.5, -0.5, 0))
    arm = build.connect(
        arm_el,
        arm_conn,
        to=cap.find_connector("open_stud", toward=bl.Direction.LEFT),
        mounting=bl.Mounting(angle=180),
        name="arm",
    )
    # Lamp head: 98100 cone attached to arm's front stud
    cone_el = bl.Element("98100", WHITE)
    cone_conn = cone_el.find_connector("antistud", toward=bl.Position(-0.5, -0.5, 0))
    cone = build.connect(
        cone_el,
        cone_conn,
        to=arm.find_connector("stud", toward=bl.Direction.FRONT),
        mounting=bl.Mounting(angle=180),
        name="cone",
    )
    # Yellow lens inserted into cone's open_stud
    build.connect(
        bl.Element("6141", TRANS_YELLOW),
        "tube",
        to=cone.find_connector("open_stud"),
        mounting=bl.Mounting(flip=False),
        name="lens",
    )

    # Mezzanine deck
    build.add(bl.plate(12, 2, WHITE), position=(-6, -1, 5.333), name="mezz")

    # Support posts
    for i, (x, y) in enumerate([(-6, 0), (-6, -1), (0, 0), (5, 0), (5, -1)]):
        build.add(bl.brick(1, 1, 5, WHITE), position=(x, y, 0.333), name=f"post_{i}")

    # Rail posts (two heights) and rails
    for j, px in enumerate([-5, -3, -1, 1, 3, 5]):
        build.add(bl.brick(1, 1, 1, WHITE), position=(px, -1, 5.667), name=f"railpost_{j}_lo")
        build.add(bl.brick(1, 1, 1, WHITE), position=(px, -1, 6.667), name=f"railpost_{j}_hi")
    for j, px in enumerate([-6, -4, -2, 0, 2, 4]):
        build.add(bl.brick(2, 1, 1, WHITE), position=(px, -1, 7.667), name=f"rail_{j}")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counter = build.list_elements()

    # Custom checks
    tests.check("yellow door (838)", any(e.ldraw_id == "838" for e in counter), str(counter))
    tests.check("control panel (3068bp58)", any(e.ldraw_id == "3068bp58" for e in counter), str(counter))
    tests.check("lamp head (98100)", any(e.ldraw_id == "98100" for e in counter), str(counter))
    tests.check("yellow lens (6141)", any(e.ldraw_id == "6141" for e in counter), str(counter))

    mezz = build.named("mezz")
    tests.check("mezzanine deck at z>=5", mezz.bounding_box[0].z >= 5.0, f"mezz z={mezz.bounding_box[0].z}")

    return tests.report()
