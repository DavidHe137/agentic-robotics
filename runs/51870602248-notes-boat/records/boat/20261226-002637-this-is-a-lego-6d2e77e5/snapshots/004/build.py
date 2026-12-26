import bricklayer as bl
from brickwright import TestContext
from collections import Counter


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ---------------------------------------------------------------- hull
    hull = bl.fill_box((0, 0, 0), (6, 16, 2), bl.Color.RED)
    build.add(hull, (0, 0, 0), name="hull")

    # ---------------------------------------------------------------- deck
    for y in range(0, 16, 2):
        build.add(bl.plate(6, 2, bl.Color.LIGHT_BLUISH_GRAY), (0, y, 2.0), name=f"deck_{y}")

    # ------------------------------------------------------------- cabin
    # Orange band (two 4x2 bricks) at z=7/3..3
    build.add(bl.brick(4, 2, 1, bl.Color.ORANGE), (1, 3, 2.333), name="band_front")
    build.add(bl.brick(4, 2, 1, bl.Color.ORANGE), (1, 5, 2.333), name="band_back")

    # Front windows (two, glass facing front / world -y)
    win_front = bl.window(2, 1, 2, pane_variant=bl.PaneVariant.SOLID,
                          pane_color=bl.Color.TRANS_LIGHT_BLUE,
                          frame_color=bl.Color.WHITE)
    build.add(win_front, (1, 3, 3.333), name="win_front_left")
    win_front2 = bl.window(2, 1, 2, pane_variant=bl.PaneVariant.SOLID,
                          pane_color=bl.Color.TRANS_LIGHT_BLUE,
                          frame_color=bl.Color.WHITE)
    build.add(win_front2, (3, 3, 3.333), name="win_front_right")

    # Side windows (glass facing outward)
    win_side_l = bl.window(2, 1, 2, pane_variant=bl.PaneVariant.SOLID,
                          pane_color=bl.Color.TRANS_LIGHT_BLUE,
                          frame_color=bl.Color.WHITE)
    build.add(win_side_l, (1, 4, 3.333), rotation=bl.Rotation.DEG_270, name="win_side_left")
    win_side_r = bl.window(2, 1, 2, pane_variant=bl.PaneVariant.SOLID,
                          pane_color=bl.Color.TRANS_LIGHT_BLUE,
                          frame_color=bl.Color.WHITE)
    build.add(win_side_r, (4, 4, 3.333), rotation=bl.Rotation.DEG_90, name="win_side_right")

    # Back wall (white, two stacked 4x1 bricks)
    build.add(bl.brick(4, 1, 1, bl.Color.WHITE), (1, 6, 3.333), name="wall_back_low")
    build.add(bl.brick(4, 1, 1, bl.Color.WHITE), (1, 6, 4.333), name="wall_back_high")

    # White lintels over the window band
    build.add(bl.brick(4, 2, 1, bl.Color.WHITE), (1, 3, 5.333), name="lintel_front")
    build.add(bl.brick(4, 2, 1, bl.Color.WHITE), (1, 5, 5.333), name="lintel_back")

    # Orange roof (two 4x2 bricks)
    build.add(bl.brick(4, 2, 1, bl.Color.ORANGE), (1, 3, 6.333), name="roof_front")
    build.add(bl.brick(4, 2, 1, bl.Color.ORANGE), (1, 5, 6.333), name="roof_back")

    # ------------------------------------------------------------- crane
    build.add(bl.brick(2, 2, 1, bl.Color.BLACK), (2, 12, 2.333), name="crane_base")
    build.add(bl.brick(2, 2, 3, bl.Color.BLACK), (2, 12, 3.333), name="crane_mast")

    bracket_elem = bl.Element("3700", bl.Color.BLACK)
    bracket = build.add_raw(
        bracket_elem,
        bl.Pose(bl.Rotation.DEG_90.matrix, bl.Position(3.5, 13.0, 6.333)),
        name="bracket",
    )

    pin1_elem = bl.Element("3673", bl.Color.BLACK)
    pin1 = build.connect(
        pin1_elem,
        pin1_elem.find_connector("pin", toward=bl.Position(1, 0, 0)),
        to=bracket.find_connector("pin_hole"),
        name="pin1",
    )

    boom_elem = bl.Element("32523", bl.Color.BLACK)
    boom = build.connect(
        boom_elem,
        boom_elem.find_connector("pin_hole", toward=bl.Position(0, -1, 0.417)),
        to=pin1.find_connector("pin", toward=bl.Position(4.6, 13, 6.916)),
        mounting=bl.Mounting(angle=45),
        name="boom",
    )

    # Hook pin at the boom tip (world pin axis along x at the boom's far end)
    pin2_elem = bl.Element("3673", bl.Color.BLACK)
    pin2 = build.connect(
        pin2_elem,
        pin2_elem.find_connector("pin", toward=bl.Position(1, 0, 0)),
        to=boom.find_connector("pin_hole", toward=bl.Position(4.6, 14.414, 8.095)),
        name="pin2",
    )

    # Hook hanging straight down from that tip pin
    hook_elem = bl.Element("42074", bl.Color.BLACK)
    hook = build.connect(
        hook_elem,
        hook_elem.find_connector("pin_hole"),
        to=pin2.find_connector("pin", toward=bl.Position(5.7, 14.414, 8.095)),
        target_rotation=bl.Rotation.DEG_0,
        target_position=bl.Position(5.7, 14.414, 8.095),
        name="hook",
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    colors = Counter(p.content.color for p in build.flattened_placements)

    tests.check("red hull elements", colors.get(bl.Color.RED, 0) >= 20,
                f"red={colors.get(bl.Color.RED, 0)}")
    tests.check("grey deck plates", colors.get(bl.Color.LIGHT_BLUISH_GRAY, 0) == 8,
                f"grey={colors.get(bl.Color.LIGHT_BLUISH_GRAY, 0)}")
    tests.check("orange band+roof bricks", colors.get(bl.Color.ORANGE, 0) == 4,
                f"orange={colors.get(bl.Color.ORANGE, 0)}")
    tests.check("white cabin wall/lintel bricks", colors.get(bl.Color.WHITE, 0) >= 4,
                f"white={colors.get(bl.Color.WHITE, 0)}")
    tests.check("blue glass panes", colors.get(bl.Color.TRANS_LIGHT_BLUE, 0) == 4,
                f"glass={colors.get(bl.Color.TRANS_LIGHT_BLUE, 0)}")
    tests.check("black crane parts", colors.get(bl.Color.BLACK, 0) >= 5,
                f"black={colors.get(bl.Color.BLACK, 0)}")
    tests.check("height >= 8 bricks", build.bounding_box[1].z >= 8.0,
                f"top={build.bounding_box[1].z:.2f}")
    tests.check("over 35 parts", build.brick_count >= 35,
                f"parts={build.brick_count}")
    return tests.report()
