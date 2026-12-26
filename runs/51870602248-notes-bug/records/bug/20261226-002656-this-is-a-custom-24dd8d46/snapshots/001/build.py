import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    b = bl.LegoBuild()

    # ---- BASE + PEDESTAL -------------------------------------------------
    b.add(bl.plate(16, 16, bl.Color.BLACK), (-8, -8, 0), name="base")
    b.add(bl.plate(4, 4, bl.Color.BLACK), (-2, -2, 1 / 3), name="pedestal1")
    b.add(bl.plate(4, 4, bl.Color.BLACK), (-2, -2, 2 / 3), name="pedestal2")
    b.add(bl.plate(4, 4, bl.Color.BLACK), (-2, -2, 1.0), name="pedestal3")

    # ---- TORAX -----------------------------------------------------------
    thorax = b.add(
        bl.Element("6222", bl.Color.DARK_BLUE), (-2, -2, 4 / 3), name="thorax"
    )

    # ---- HEAD / EYES -----------------------------------------------------
    head = b.add(bl.Element("3941", bl.Color.BLACK), (-1, -2, 7 / 3), name="head")
    eye = b.add(
        bl.Element("3003pe7", bl.Color.BLACK), (-1, -2, 10 / 3), name="eye"
    )

    # ---- ANTENNAE (front top studs of the eye block) ---------------------
    ant_el = bl.Element("3957a", bl.Color.BLACK)
    tube = ant_el.find_connector("tube")
    for sx in (-0.5, 0.5):
        b.connect(
            ant_el,
            tube,
            to=eye.find_connector("stud", toward=bl.Position(sx, -1.5, 4.333)),
            name=f"antenna_{sx}",
        )

    # ---- DECORATIVE MAGENTA CONES on thorax studs -------------------------
    for sx in (-1.5, 1.5):
        for sy in (-0.5, 0.5):
            b.add(
                bl.Element("4589", bl.Color.MAGENTA),
                (sx - 0.5, sy - 0.5, 7 / 3),
                name=f"cone_{sx}_{sy}",
            )

    # ---- LEGS (pin + 45-degree beam, one each side) -----------------------
    for sign, side in ((1, "left"), (-1, "right")):
        hole = thorax.find_connector(
            "pin_hole", toward=bl.Position(1.5 * sign, 0, 1.9167)
        )
        pin_el = bl.Element("3673", bl.Color.BLACK)
        pin = b.connect(
            pin_el,
            pin_el.find_connector("pin", toward=bl.Position(-0.55 * sign, 0, 0)),
            to=hole,
            name=f"{side}_pin",
        )
        beam_el = bl.Element("43857", bl.Color.BLACK)
        beam_hole = beam_el.find_connector(
            "pin_hole", toward=bl.Position(0, 0.5, 0.417)
        )
        out = pin.find_connector(
            "pin", toward=bl.Position(2.6 * sign, 0, 1.9167)
        )
        b.connect(
            beam_el,
            beam_hole,
            to=out,
            mounting=bl.Mounting(angle=45),
            name=f"{side}_leg",
        )

    # ---- FRONT CLAW (magenta) --------------------------------------------
    front_hole = thorax.find_connector(
        "pin_hole", toward=bl.Position(0, -1.5, 1.9167)
    )
    pin_el = bl.Element("3673", bl.Color.BLACK)
    front_pin = b.connect(
        pin_el,
        pin_el.find_connector("pin", toward=bl.Position(0.55, 0, 0)),
        to=front_hole,
        name="front_pin",
    )
    out_front = front_pin.find_connector(
        "pin", toward=bl.Position(0, -2.6, 1.9167)
    )
    claw_el = bl.Element("32506", bl.Color.MAGENTA)
    claw_hole = claw_el.find_connector("pin_hole")
    b.connect(
        claw_el,
        claw_hole,
        to=out_front,
        mounting=bl.Mounting(angle=0, flip=True, offset=-0.5),
        name="claw",
    )

    # ---- TAIL (two round columns + magenta stingers) ----------------------
    for sx in (-0.5, 0.5):
        b.add(
            bl.Element("3062b", bl.Color.DARK_BLUE),
            (sx - 0.5, 1.0, 7 / 3),
            name=f"tail1_{sx}",
        )
        b.add(
            bl.Element("3062b", bl.Color.BLACK),
            (sx - 0.5, 1.0, 10 / 3),
            name=f"tail2_{sx}",
        )
        b.add(
            bl.Element("4589", bl.Color.MAGENTA),
            (sx - 0.5, 1.0, 13 / 3),
            name=f"tail_stinger_{sx}",
        )

    return b


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    magenta = sum(
        n for el, n in build.list_elements().items() if el.color == bl.Color.MAGENTA
    )
    dark_blue = sum(
        n
        for el, n in build.list_elements().items()
        if el.color == bl.Color.DARK_BLUE
    )
    tests.check("magenta accent count", magenta >= 7, f"{magenta} magenta parts")
    tests.check("dark blue accents", dark_blue >= 3, f"{dark_blue} dark blue parts")
    tests.check(
        "detailed build (>= 20 elements)",
        build.brick_count >= 20,
        f"{build.brick_count} parts",
    )
    tests.check(
        "tall antennae", build.bounding_box[1].z >= 7.5,
        f"top z = {build.bounding_box[1].z:.2f}",
    )
    return tests.report()
