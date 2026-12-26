import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    DEG90 = bl.Rotation.DEG_90
    RED = bl.Color.RED
    BLACK = bl.Color.BLACK
    YELLOW = bl.Color.YELLOW
    ORANGE = bl.Color.TRANS_ORANGE

    # ---------- Chassis: two 6x6 slabs, 3 plates each (z 0..1.0) ----------
    slab1_l = build.add(bl.plate(6, 6, color=BLACK), bl.Position(-3, 0, 0))
    slab1_m = build.stack(bl.plate(6, 6, color=BLACK), on=slab1_l)
    slab1_t = build.stack(bl.plate(6, 6, color=BLACK), on=slab1_m)
    slab2_l = build.add(bl.plate(6, 6, color=BLACK), bl.Position(-3, 6, 0))
    slab2_m = build.stack(bl.plate(6, 6, color=BLACK), on=slab2_l)
    slab2_t = build.stack(bl.plate(6, 6, color=BLACK), on=slab2_m)

    # ---------- Technic mounts (axle holders) ----------
    # 73230 Technic Brick 1x1 with Axlehole, rotated so its hole runs along x.
    m_rf = build.add(bl.Element("73230", BLACK), bl.Position(2, 2, 1.0), rotation=DEG90, name="mount_rf")
    m_lf = build.add(bl.Element("73230", BLACK), bl.Position(-3, 2, 1.0), rotation=DEG90, name="mount_lf")
    m_rr = build.add(bl.Element("73230", BLACK), bl.Position(2, 8, 1.0), rotation=DEG90, name="mount_rr")
    m_lr = build.add(bl.Element("73230", BLACK), bl.Position(-3, 8, 1.0), rotation=DEG90, name="mount_lr")

    # ---------- Axles ----------
    axle_f = build.connect(
        bl.Element("3707", BLACK), "axle",
        to=m_rf.find_connector("axle_hole"),
        mounting=bl.Mounting(offset=+2.5),
        name="axle_front",
    )
    axle_r = build.connect(
        bl.Element("3707", BLACK), "axle",
        to=m_rr.find_connector("axle_hole"),
        mounting=bl.Mounting(offset=+2.5),
        name="axle_rear",
    )

    # ---------- Wheels ----------
    build.connect(
        bl.Element("4185bc01", BLACK), "axle_hole",
        to=axle_f.find_connector("axle"),
        target_rotation=DEG90,
        mounting=bl.Mounting(offset=-3.25),
        name="wheel_fr",
    )
    build.connect(
        bl.Element("4185bc01", BLACK), "axle_hole",
        to=axle_f.find_connector("axle"),
        target_rotation=DEG90,
        mounting=bl.Mounting(offset=+3.25),
        name="wheel_fl",
    )
    build.connect(
        bl.Element("4185bc01", BLACK), "axle_hole",
        to=axle_r.find_connector("axle"),
        target_rotation=DEG90,
        mounting=bl.Mounting(offset=-3.25),
        name="wheel_rr",
    )
    build.connect(
        bl.Element("4185bc01", BLACK), "axle_hole",
        to=axle_r.find_connector("axle"),
        target_rotation=DEG90,
        mounting=bl.Mounting(offset=+3.25),
        name="wheel_rl",
    )

    # ---------- Nose (red slope) ----------
    build.add(bl.slope(4, 2, 1, color=RED), bl.Position(-2, 0, 1.0), name="nose")

    # Yellow nose accent + black stripes + translucent-orange headlights
    build.add(bl.plate(4, 1, color=YELLOW), bl.Position(-2, 1, 2.0), name="nose_yellow")
    build.add(bl.plate(1, 1, color=BLACK), bl.Position(-2, 1, 2.333), name="nose_stripe_l")
    build.add(bl.plate(1, 1, color=BLACK), bl.Position(1, 1, 2.333), name="nose_stripe_r")
    build.add(bl.Element("6141", ORANGE), bl.Position(-1, 1, 2.333), name="headlight_l")
    build.add(bl.Element("6141", ORANGE), bl.Position(0, 1, 2.333), name="headlight_r")

    # ---------- Fenders (red): left & right rails along the cockpit ----------
    for x in (-2, 1):
        build.add(bl.brick(2, 1, 1, color=RED), bl.Position(x, 3, 1.0), rotation=DEG90, name=f"fender_a_{x}")
        build.add(bl.brick(2, 1, 1, color=RED), bl.Position(x, 5, 1.0), rotation=DEG90, name=f"fender_b_{x}")
        build.add(bl.brick(1, 1, 1, color=RED), bl.Position(x, 7, 1.0), name=f"fender_c_{x}")

    # Fender black stripes (10 x plate 1x1)
    for x in (-2, 1):
        for y in (3, 4, 5, 6, 7):
            build.add(bl.plate(1, 1, color=BLACK), bl.Position(x, y, 2.0), name=f"fender_stripe_{x}_{y}")

    # ---------- Cockpit ----------
    build.add(bl.plate(2, 2, color=BLACK), bl.Position(-1, 3, 1.0), name="cockpit_floor_a")
    build.add(bl.plate(2, 2, color=BLACK), bl.Position(-1, 5, 1.0), name="cockpit_floor_b")
    build.add(bl.brick(2, 1, 1, color=BLACK), bl.Position(-1, 7, 1.0), name="seat")
    build.add(bl.Element("3829c01", BLACK), bl.Position(-1, 3, 1.333), name="steering")

    # ---------- Rear deck / wall with yellow accent ----------
    build.add(bl.brick(4, 2, 1, color=RED), bl.Position(-2, 9, 1.0), name="rear_deck")
    build.add(bl.plate(4, 1, color=YELLOW), bl.Position(-2, 10, 2.0), name="rear_yellow")
    build.add(bl.brick(4, 1, 1, color=RED), bl.Position(-2, 11, 1.0), name="rear_wall")
    build.add(bl.plate(1, 1, color=BLACK), bl.Position(-2, 9, 2.0), name="rear_stripe_l")
    build.add(bl.plate(1, 1, color=BLACK), bl.Position(1, 9, 2.0), name="rear_stripe_r")

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = build.list_elements()

    def count(ldraw_id, color=None):
        total = 0
        for el, n in elements.items():
            if el.ldraw_id == ldraw_id and (color is None or el.color == color):
                total += n
        return total

    # Chassis: 6 black 6x6 plates (2 slabs x 3)
    tests.check("chassis: six black 6x6 plates", count("3958", bl.Color.BLACK) == 6,
                f"found {count('3958', bl.Color.BLACK)}")
    # Wheels: 4 technic wheels
    tests.check("four translucent-free black wheels", count("4185bc01", bl.Color.BLACK) == 4,
                f"found {count('4185bc01', bl.Color.BLACK)}")
    # Black racing stripes: 2 nose + 10 fender + 2 rear = 14
    black_1x1 = sum(n for el, n in elements.items()
                    if el.ldraw_id == "3024" and el.color == bl.Color.BLACK)
    tests.check("14 black 1x1 racing stripes", black_1x1 == 14, f"found {black_1x1}")
    # Yellow accents front and rear
    yellow_4x1 = sum(n for el, n in elements.items()
                    if el.color == bl.Color.YELLOW)
    tests.check("yellow accents (nose + rear)", yellow_4x1 == 2, f"found {yellow_4x1}")
    # Translucent orange headlights
    headlights = sum(n for el, n in elements.items()
                     if el.ldraw_id == "6141" and el.color == bl.Color.TRANS_ORANGE)
    tests.check("two translucent orange headlights", headlights == 2, f"found {headlights}")
    # Red body shell pieces
    red_pieces = sum(n for el, n in elements.items() if el.color == bl.Color.RED)
    tests.check("red body shell (nose + 6 fenders + deck + wall)", red_pieces == 9,
                f"found {red_pieces}")
    # Technic axles
    tests.check("two technic axles", count("3707") == 2, f"found {count('3707')}")
    # Reasonable size
    tests.check("over 40 parts", build.brick_count > 40, f"bricks: {build.brick_count}")

    return tests.report()
