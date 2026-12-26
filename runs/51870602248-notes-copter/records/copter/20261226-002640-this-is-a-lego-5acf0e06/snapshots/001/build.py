import bricklayer as bl
from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ---- landing skids (black) ----
    left_skid = build.add(bl.plate(14, 2, bl.Color.BLACK),
                          bl.Position(-3, 1, 0), bl.Rotation.DEG_90, name="skid_left")
    right_skid = build.add(bl.plate(14, 2, bl.Color.BLACK),
                           bl.Position(1, 1, 0), bl.Rotation.DEG_90, name="skid_right")

    # ---- struts ----
    for y in (2, 4, 6, 8, 10, 12):
        build.add(bl.brick(1, 1, 1, bl.Color.BLACK), bl.Position(-2, y, bl.PLATE))
        build.add(bl.brick(1, 1, 1, bl.Color.BLACK), bl.Position(2, y, bl.PLATE))

    # ---- blue fuselage tub (6 blue rows) ----
    for y in (2, 4, 6, 8, 10, 12):
        build.add(bl.brick(6, 2, 1, bl.Color.BLUE), bl.Position(-3, y, 4 * bl.PLATE))

    # ---- white panels: front wall, side walls, back wall ----
    build.add(bl.brick(6, 2, 1, bl.Color.WHITE), bl.Position(-3, 2, 7 * bl.PLATE), name="front_wall")
    for y in (4, 6, 8):
        build.add(bl.brick(2, 1, 1, bl.Color.WHITE), bl.Position(-3, y, 7 * bl.PLATE), bl.Rotation.DEG_90)
        build.add(bl.brick(2, 1, 1, bl.Color.WHITE), bl.Position(2, y, 7 * bl.PLATE), bl.Rotation.DEG_90)
    build.add(bl.brick(6, 2, 1, bl.Color.WHITE), bl.Position(-3, 8, 7 * bl.PLATE), name="back_wall")

    # ---- tail stack (blue column + white column) ----
    build.add(bl.brick(1, 1, 1, bl.Color.BLUE), bl.Position(0, 13, 7 * bl.PLATE), name="tail_col_blue")
    build.add(bl.brick(1, 1, 1, bl.Color.WHITE), bl.Position(0, 13, 10 * bl.PLATE), name="tail_col_white")

    # ---- open cockpit details ----
    build.add(bl.brick(1, 1, 1, bl.Color.BLACK), bl.Position(0, 5, 7 * bl.PLATE), name="console")

    # ---- windscreen (transparent light blue 45deg slope) ----
    build.add(bl.slope(4, 2, 1, bl.Color.TRANS_LIGHT_BLUE), bl.Position(-2, 3, 10 * bl.PLATE), name="windscreen")

    # ---- engine mast ----
    mast = build.add(bl.brick(1, 1, 3, bl.Color.BLACK), bl.Position(0, 9, 10 * bl.PLATE), name="mast")
    mast_top = mast.find_connector("stud")

    # ---- main rotor (4-blade) ----
    rotor_el = bl.Element("3461", bl.Color.BLACK)
    antistud = None
    for c in rotor_el.find_connectors("antistud"):
        if abs(c.position.x) < 1e-6 and abs(c.position.y) < 1e-6 and abs(c.position.z) < 1e-6:
            antistud = c
    build.connect(rotor_el, antistud, to=mast_top)

    # ---- tail fin ----
    fin_el = bl.Element("73230", bl.Color.WHITE)
    fin = build.connect(
        fin_el, fin_el.find_connector("antistud"),
        to=build.named("tail_col_white").find_connector("stud"),
        target_rotation=bl.Rotation.DEG_270,
    )

    # ---- tail axle ----
    axle_el = bl.Element("4519", bl.Color.BLACK)
    axle = build.connect(axle_el, axle_el.find_connector("axle"),
                         to=fin.find_connector("axle_hole"))

    # ---- tail rotor (2-blade) ----
    tail_el = bl.Element("2711", bl.Color.BLACK)
    build.connect(
        tail_el, tail_el.find_connector("axle_hole"),
        to=axle.find_connector("axle"),
        target_rotation=bl.rotation_about(bl.Direction.BACK.value, -90),
        mounting=bl.Mounting(offset=1.0),
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # the rotational and aerostructural details
    counts = build.list_elements()
    id_counts = {}
    for el, n in counts.items():
        id_counts[el.spec.ldraw_id] = id_counts.get(el.spec.ldraw_id, 0) + n
    tests.check("main rotor (1x 3461)", id_counts.get("3461", 0) == 1, f"got {id_counts.get('3461', 0)}")
    tests.check("tail rotor (1x 2711)", id_counts.get("2711", 0) == 1, f"got {id_counts.get('2711', 0)}")
    tests.check("tail fin (1x 73230)", id_counts.get("73230", 0) == 1, f"got {id_counts.get('73230', 0)}")
    tests.check("skid pair (2x 91988)", id_counts.get("91988", 0) == 2, f"got {id_counts.get('91988', 0)}")

    bbox = build.bounding_box
    height = bbox[1].z - bbox[0].z
    width = (bbox[1].x - bbox[0].x)
    depth = (bbox[1].y - bbox[0].y)
    tests.check("rotor height >= 6.5 bricks", height >= 6.5, f"height {height:.3f}")
    tests.check("rotor diameter >= 5 studs", width >= 5, f"width {width:.3f}")
    tests.check("fuselage length >= 12 studs", depth >= 12, f"depth {depth:.3f}")
    tests.check("over 35 parts", build.brick_count >= 35, f"{build.brick_count}")
    return tests.report()
