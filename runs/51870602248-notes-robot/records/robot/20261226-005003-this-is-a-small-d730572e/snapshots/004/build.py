import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # --- Legs (feet with round "wheel" discs) ---
    foot_l = build.add(bl.Element("4032a", bl.Color.BLACK), (-2, -1, 0), name="foot_l")
    foot_r = build.add(bl.Element("4032a", bl.Color.BLACK), (0, -1, 0), name="foot_r")
    leg_l = build.stack(
        bl.brick(2, 2, 3, color=bl.Color.BLACK), on=foot_l, name="leg_l"
    )
    leg_r = build.stack(
        bl.brick(2, 2, 3, color=bl.Color.BLACK), on=foot_r, name="leg_r"
    )

    # --- Torso: two yellow 4x2 bricks ---
    torso1 = build.stack(
        bl.brick(4, 2, 1, color=bl.Color.YELLOW), on=leg_l, name="torso1"
    )
    torso2 = build.stack(
        bl.brick(4, 2, 1, color=bl.Color.YELLOW), on=torso1, name="torso2"
    )

    # --- Head: two stacked black 2x2 bricks, centered on torso2 ---
    head_lower = build.stack(
        bl.brick(2, 2, 1, color=bl.Color.BLACK),
        on=torso2,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="head_lower",
    )
    head = build.stack(
        bl.brick(2, 2, 1, color=bl.Color.BLACK),
        on=head_lower,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="head",
    )

    # --- Shoulders (technic bricks, pinned arms with wheel hands) ---
    boss_r = build.add(
        bl.Element("3700", bl.Color.BLACK),
        (1, -1, 16 / 3),
        rotation=bl.Rotation.DEG_90,
        name="boss_r",
    )
    boss_l = build.add(
        bl.Element("3700", bl.Color.BLACK),
        (-2, -1, 16 / 3),
        rotation=bl.Rotation.DEG_90,
        name="boss_l",
    )

    for side, boss, toward, tag in (
        (+1, boss_r, (0.55, 0, 0), "r"),
        (-1, boss_l, (-0.55, 0, 0), "l"),
    ):
        # Technic pin from the shoulder boss outward
        pin_el = bl.Element("3673", bl.Color.BLACK)
        src = pin_el.find_connector("pin", toward=toward)
        pin = build.connect(
            pin_el, src, to=boss.find_connector("pin_hole"), name=f"pin_{tag}"
        )
        far = [c for c in pin.connectors if (c.position.x * side) > 2.0][0]

        # Arm: technic brick mated to the far end of the pin
        arm_el = bl.Element("3700", bl.Color.BLACK)
        arm = build.connect(arm_el, "pin_hole", to=far, name=f"arm_{tag}")

        # Wheel-like hand: 1x1 round plate on the arm's front open stud
        stud = [
            c for c in arm.connectors if c.type.name == "open_stud" and c.position.y < -0.3
        ][0]
        hand_el = bl.Element("6141", bl.Color.BLACK)
        build.connect(hand_el, "tube", to=stud, name=f"hand_{tag}")

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    els = build.list_elements()

    def count(part_id):
        return sum(n for el, n in els.items() if el.ldraw_id == part_id)

    tests.check("brick count is 16", build.brick_count == 16)
    tests.check("2 wheel feet (4032a)", count("4032a") == 2)
    tests.check("2 wheel hands (6141)", count("6141") == 2)
    tests.check(
        "wheel hands rest on arm open studs",
        all(
            build.named(f"hand_{tag}").bounding_box[0].z > 6.0
            for tag in ("l", "r")
        ),
    )
    tests.check(
        "feet rest on the ground",
        all(build.named(f"foot_{tag}").bounding_box[0].z <= 0.001 for tag in ("l", "r")),
    )
    tests.check(
        "head rises above the shoulder bosses",
        build.named("head").bounding_box[1].z
        > build.named("boss_r").bounding_box[1].z + 0.5,
    )
    tests.check("4 technic bricks (2 bosses + 2 arms)", count("3700") == 4)
    tests.check("2 technic pins", count("3673") == 2)
    tests.check(
        "head is centered over torso (x-span of head == torso center)",
        abs((build.named("head").bounding_box[0].x + build.named("head").bounding_box[1].x) / 2) < 0.05,
    )
    tests.check(
        "two yellow torso bricks (4x2x1)",
        sum(n for el, n in els.items() if el.ldraw_id == "3001" and el.color == bl.Color.YELLOW) == 2,
    )

    return tests.report()
