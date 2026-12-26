import bricklayer as bl
from brickwright import TestContext

WHITE = bl.Color.WHITE
YELLOW = bl.Color.YELLOW
TRANS_YELLOW = bl.Color.TRANS_YELLOW


def create_build():
    build = bl.LegoBuild()

    # ---- base plate (single 12 x 6 slab) ----
    base = build.add(bl.plate(12, 6, color=WHITE), position=(-6, -5, 0), name="base")

    # ---- cabinet (level 1) with yellow door ----
    cup = build.add(bl.Element("837", WHITE), position=(-5, -3, 0.333), name="cabinet")
    door = build.connect(
        bl.Element("838", YELLOW), "hinge_43_in",
        to=cup.find_connector("hinge_43_on", toward=bl.Direction.RIGHT),
        name="door",
    )

    # ---- console block (right side of base) ----
    console = build.add(
        bl.fill_box((1, -3, 0.333), (5, 1, 2.333), WHITE),
        position=(1, -3, 0.333), name="console",
    )

    # ---- control panel on console top ----
    panel = build.add(
        bl.Element("3068bp58", WHITE), position=(1, -2, 2.333), name="panel",
    )

    # ---- articulated lamp on console top (right side) ----
    lamp_base = build.add(
        bl.plate(2, 2, color=WHITE), position=(3, -1, 2.333), name="lamp_base",
    )
    hbase = build.add(
        bl.Element("3937", WHITE), position=(3, -1, 2.667), name="hinge_base",
    )
    cap = build.connect(
        bl.Element("3938", WHITE), "hinge_12_in",
        to=hbase.find_connector("hinge_12_on"),
        mounting=bl.Mounting(angle=45), name="hinge_cap",
    )
    arm_el = bl.plate(2, 2, color=WHITE)
    ants = arm_el.find_connectors("antistud")
    src = [c for c in ants if c.position.y < 0][0]  # front antistud
    arm = build.connect(
        arm_el, src,
        to=cap.find_connector("open_stud", toward=bl.Direction.LEFT),
        mounting=bl.Mounting(angle=180), name="arm",
    )

    # lamp head: truncated cone as a shade
    cone_el = bl.Element("98100", WHITE)
    cone_ants = cone_el.find_connectors("antistud")
    cone_src = [c for c in cone_ants if c.position.x < 0 and c.position.y < 0][0]
    cone = build.connect(
        cone_el, cone_src,
        to=arm.find_connector("stud", toward=bl.Direction.FRONT),
        mounting=bl.Mounting(angle=180), name="cone",
    )

    # yellow lens fitting into the lamp's open neck
    lens = build.connect(
        bl.Element("6141", TRANS_YELLOW), "tube",
        to=cone.find_connector("open_stud"),
        mounting=bl.Mounting(flip=False), name="lens",
    )

    # ---- mezzanine deck (back strip) with posts and railing ----
    mezz = build.add(bl.plate(12, 2, color=WHITE), position=(-6, -1, 5.333), name="mezz")
    for i, (px, py) in enumerate([
        (-6, 0), (-6, -1), (0, 0), (5, 0), (5, -1),
    ]):
        build.add(bl.brick(1, 1, 5, color=WHITE), position=(px, py, 0.333), name=f"post_{i}")
    for j, px in enumerate([-5, -3, -1, 1, 3, 5]):
        build.add(bl.brick(1, 1, 1, color=WHITE), position=(px, -1, 5.667), name=f"railpost_{j}_lo")
        build.add(bl.brick(1, 1, 1, color=WHITE), position=(px, -1, 6.667), name=f"railpost_{j}_hi")
    for k, px in enumerate([-6, -4, -2, 0, 2, 4]):
        build.add(bl.brick(2, 1, 1, color=WHITE), position=(px, -1, 7.667), name=f"rail_{k}")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = build.list_elements()

    def count(part_id, color=None):
        return sum(v for k, v in counts.items()
                   if k.ldraw_id == part_id and (color is None or k.color == color))

    tests.check("yellow door present (838)", count("838", YELLOW) == 1,
                f"found {count('838', YELLOW)}")
    tests.check("control panel present (3068bp58)", count("3068bp58") == 1,
                f"found {count('3068bp58')}")
    tests.check("lamp head present (98100)", count("98100") == 1,
                f"found {count('98100')}")
    tests.check("yellow lens present (6141)", count("6141", TRANS_YELLOW) == 1,
                f"found {count('6141', TRANS_YELLOW)}")
    tests.check("multiple levels (mezz deck present)",
                build.named("mezz").bounding_box[0].z >= 5.0,
                f"mezz bottom z={build.named('mezz').bounding_box[0].z:.2f}")
    return tests.report()
