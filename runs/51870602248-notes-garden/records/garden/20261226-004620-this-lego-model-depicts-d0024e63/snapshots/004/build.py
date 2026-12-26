import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # Fixed turntable base (fixed to ground)
    build.add(bl.Element("3680", bl.Color.WHITE), position=(-1, -1, 0), name="base")

    # Rotating hub (revolute turntable)
    base = build.named("base")
    build.connect(
        bl.Element("3679", bl.Color.WHITE),
        "turntable_pin",
        to=base.find_connector("turntable_socket"),
        motion=bl.MotionRange(bl.Revolute(-180), bl.Revolute(180)),
        name="hub",
    )

    # Pedestal stack (dark green)
    prev = "hub"
    for i in range(4):
        prev = build.stack(
            bl.plate(6, 4, color=bl.Color.DARK_GREEN),
            on=prev,
            anchor=bl.Anchor.CENTER,
            target_anchor=bl.Anchor.CENTER,
            name=f"ped{i}",
        )

    # Interconnected green base bed
    build.stack(
        bl.plate(10, 6, color=bl.Color.LIME),
        on="ped3",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="bed",
    )

    # Zone plates: pumpkin patch (left/back) and well (right/front)
    build.add(
        bl.plate(4, 2, color=bl.Color.BRIGHT_GREEN), position=(0, -1, 2.0), name="zone_a"
    )
    build.add(
        bl.plate(4, 2, color=bl.Color.GREEN), position=(-4, -1, 2.0), name="zone_b"
    )

    # Dirt patch (with studs so pumpkins mate)
    build.stack(
        bl.plate(4, 2, color=bl.Color.DARK_BROWN),
        on="zone_a",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="dirt",
    )

    # Pumpkins and stems
    build.add(bl.Element("3941", bl.Color.ORANGE), position=(0, -1, 2.667), name="pump_a")
    build.add(bl.Element("3941", bl.Color.ORANGE), position=(2, -1, 2.667), name="pump_b")
    build.add(bl.Element("3062a", bl.Color.GREEN), position=(0, 0, 3.667), name="stem_a")
    build.add(bl.Element("3062a", bl.Color.GREEN), position=(3, 0, 3.667), name="stem_b")

    # Cylindrical well (3 round bricks)
    build.stack(
        bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY),
        on="zone_b",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="well_1",
    )
    build.stack(
        bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY),
        on="well_1",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="well_2",
    )
    build.stack(
        bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY),
        on="well_2",
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="well_3",
    )

    # White fence on the patch's back edge (far side from the default camera)
    build.add(bl.Element("33303", bl.Color.WHITE), position=(0, -3, 2.0), name="fence")

    # Ladder overhanging the front edge of the bed (toward the camera)
    build.add(
        bl.Element("4175", bl.Color.MEDIUM_BROWN),
        position=(-3, 2, 2.0),
        rotation=bl.Rotation.DEG_180,
        name="ladder",
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # Hub is a revolute turntable connection
    hub_joint = None
    for joint in build.joints:
        kind = joint.kind.name if hasattr(joint.kind, "name") else str(joint.kind)
        if kind == "REVOLUTE":
            hub_joint = joint
            break
    tests.check(
        "rotating hub joint present",
        hub_joint is not None and hub_joint.motion is not None,
        f"joints={build.joints!r}",
    )
    tests.check(
        "hub sweeps +-180 degrees",
        hub_joint is not None
        and hub_joint.motion is not None
        and abs(hub_joint.motion.lower.angle + 180) < 1e-6
        and abs(hub_joint.motion.upper.angle - 180) < 1e-6,
        f"motion={hub_joint.motion!r}" if hub_joint else "no hub joint",
    )

    # Feature counts
    counts = build.list_elements()
    pumpkins = counts.get(
        bl.Element("3941", bl.Color.ORANGE), 0
    )
    wells = counts.get(bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY), 0)
    tests.check("2 pumpkins", pumpkins == 2, f"pumpkins={pumpkins}")
    tests.check("3 well rounds", wells == 3, f"wells={wells}")
    tests.check(
        "white fence present",
        counts.get(bl.Element("33303", bl.Color.WHITE), 0) == 1,
        f"fence={counts.get(bl.Element('33303', bl.Color.WHITE), 0)}",
    )
    tests.check(
        "ladder present",
        counts.get(bl.Element("4175", bl.Color.MEDIUM_BROWN), 0) == 1,
        f"ladder={counts.get(bl.Element('4175', bl.Color.MEDIUM_BROWN), 0)}",
    )
    tests.check(
        "4x2 dirt patch",
        counts.get(bl.plate(4, 2, color=bl.Color.DARK_BROWN), 0) == 1,
        f"dirt={counts.get(bl.plate(4, 2, color=bl.Color.DARK_BROWN), 0)}",
    )

    # Whole scene fits on one turntable footprint
    tests.check(
        "scene spans at least 6x6 studs",
        (build.bounding_box[1].x - build.bounding_box[0].x) >= 10
        and (build.bounding_box[1].y - build.bounding_box[0].y) >= 6,
        f"bounds={build.bounding_box}",
    )

    return tests.report()
