import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Assemble the dual-grouphead espresso machine with an attached coffee grinder."""
    build = bl.LegoBuild()

    # ---- Baseplate -------------------------------------------------------
    build.add(
        bl.plate(16, 16, bl.Color.REDDISH_BROWN),
        bl.Position(0, 0, 0),
        name="baseplate",
    )

    # ---- Drip tray --------------------------------------------------------
    tray = build.add(
        bl.plate(10, 4, bl.Color.BLACK),
        bl.Position(1, 2, 1 / 3),
        name="drip_tray",
    )

    # ---- Machine body (black, 10x5, 4 bricks tall) ------------------------
    body_model = bl.fill_box((0, 0, 1 / 3), (10, 5, 13 / 3), bl.Color.BLACK)
    build.add(body_model, bl.Position(1, 6, 1 / 3), name="body")

    # ---- Silver trim plates on the body top -------------------------------
    front_plate = build.stack(
        bl.plate(10, 2, bl.Color.METALLIC_SILVER),
        on="body",
        anchor=bl.Anchor.FRONT_LEFT,
        target_anchor=bl.Anchor.FRONT_LEFT,
        name="trim_front",
    )
    back_plate = build.stack(
        bl.plate(10, 2, bl.Color.METALLIC_SILVER),
        on="body",
        anchor=bl.Anchor.BACK_LEFT,
        target_anchor=bl.Anchor.BACK_LEFT,
        name="trim_back",
    )

    # ---- Groupheads (metallic silver, left + right) on the tray -----------
    build.stack(
        bl.brick(2, 2, color=bl.Color.METALLIC_SILVER),
        on="drip_tray",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(2, 2, 0),
        name="grouphead_left",
    )
    build.stack(
        bl.brick(2, 2, color=bl.Color.METALLIC_SILVER),
        on="drip_tray",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(6, 2, 0),
        name="grouphead_right",
    )

    # ---- Portafilter handles (silver, 1x2, aligned under groupheads) -------
    build.stack(
        bl.brick(2, 1, color=bl.Color.METALLIC_SILVER),
        on="drip_tray",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(2, 0, 0),
        rotation=bl.Rotation.DEG_90,
        name="handle_left",
    )
    build.stack(
        bl.brick(2, 1, color=bl.Color.METALLIC_SILVER),
        on="drip_tray",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(6, 0, 0),
        rotation=bl.Rotation.DEG_90,
        name="handle_right",
    )

    # ---- Water tank on the back silver trim -------------------------------
    tank = build.stack(
        bl.brick(4, 2, color=bl.Color.TRANS_LIGHT_BLUE),
        on="trim_back",
        anchor=bl.Anchor.BACK_LEFT,
        target_anchor=bl.Anchor.BACK_LEFT,
        name="tank",
    )
    lid = build.stack(
        bl.plate(4, 2, bl.Color.METALLIC_SILVER),
        on="tank",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="tank_lid",
    )

    # ---- Two caps and a power button on the front silver trim --------------
    build.stack(
        bl.Element("3941", bl.Color.METALLIC_SILVER),
        on="trim_front",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(0, 0, 0),
        name="cap_left",
    )
    build.stack(
        bl.Element("3941", bl.Color.METALLIC_SILVER),
        on="trim_front",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(4, 0, 0),
        name="cap_right",
    )
    build.stack(
        bl.Element("3062b", bl.Color.BLACK),
        on="trim_front",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(8, 0, 0),
        name="power_button",
    )

    # ---- Grinder body ------------------------------------------------------
    grinder_model = bl.fill_box((0, 0, 1 / 3), (4, 6, 7 / 3), bl.Color.DARK_BLUISH_GRAY)
    build.add(grinder_model, bl.Position(11, 4, 1 / 3), name="grinder")

    # ---- Grinder hopper (clear, centered on top) --------------------------
    build.stack(
        bl.Element("3941", bl.Color.TRANS_CLEAR),
        on="grinder",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="hopper",
    )

    # ---- Hopper lid --------------------------------------------------------
    build.stack(
        bl.plate(2, 2, bl.Color.METALLIC_SILVER),
        on="hopper",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="hopper_lid",
    )

    # ---- Grinder buttons on the grinder top corners ------------------------
    build.stack(
        bl.Element("3062b", bl.Color.BLACK),
        on="grinder",
        anchor=bl.Anchor.FRONT_RIGHT,
        target_anchor=bl.Anchor.FRONT_RIGHT,
        offset=bl.Position(0, 0, 0),
        name="grinder_button_left",
    )
    build.stack(
        bl.Element("3062b", bl.Color.METALLIC_SILVER),
        on="grinder",
        anchor=bl.Anchor.BACK_LEFT,
        target_anchor=bl.Anchor.BACK_LEFT,
        offset=bl.Position(0, 0, 0),
        name="grinder_button_right",
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # Custom checks for the requested machine design
    parts = list(build.flattened_placements)
    colors = [p.content.color for p in parts]
    ldraw_ids = [p.content.ldraw_id for p in parts]

    tests.check(
        "brown baseplate present",
        any(c == bl.Color.REDDISH_BROWN for c in colors),
        "one reddish brown 16x16 baseplate",
    )
    tests.check(
        "two metallic silver groupheads",
        sum(1 for p in parts if p.content.ldraw_id == "3003" and p.content.color == bl.Color.METALLIC_SILVER) >= 2,
        f"{sum(1 for p in parts if p.content.ldraw_id == '3003' and p.content.color == bl.Color.METALLIC_SILVER)} silver 2x2 bricks (3003)",
    )
    tests.check(
        "transparent hopper and tank",
        sum(1 for p in parts if p.content.ldraw_id == "3941" and "TRANS" in str(p.content.color)) >= 1
        and sum(1 for p in parts if p.content.ldraw_id == "3001" and "TRANS" in str(p.content.color)) >= 1,
        "transparent clear/blue elements",
    )
    tests.check(
        "grinder placed on baseplate area",
        build.named("grinder").bounding_box[0].x >= 11 and build.named("grinder").bounding_box[0].y >= 4,
        "grinder occupies rear-right corner region",
    )
    tests.check(
        "roughly 15 studs wide at least",
        (build.bounding_box[1].x - build.bounding_box[0].x) >= 14,
        f"width {build.bounding_box[1].x - build.bounding_box[0].x:.1f} studs",
    )
    tests.check(
        "solid parts count >= 30",
        build.brick_count >= 30,
        f"{build.brick_count} parts",
    )

    return tests.report()
