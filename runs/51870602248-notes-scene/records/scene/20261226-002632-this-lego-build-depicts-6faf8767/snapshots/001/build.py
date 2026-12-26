import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ------------------------------------------------------------------ base
    build.add(
        bl.plate(16, 16, color=bl.Color.BRIGHT_GREEN),
        bl.Position(0, 0, 0),
        name="base",
    )

    # ------------------------------------------------------------ corner posts
    for (px, py) in [(0, 0), (0, 14), (14, 0), (14, 14)]:
        post = build.add(
            bl.brick(2, 2, color=bl.Color.REDDISH_BROWN),
            bl.Position(px, py, 1 / 3),
            name=f"post_{px}_{py}",
        )
        build.stack(
            bl.brick(2, 2, color=bl.Color.REDDISH_BROWN),
            on=post,
            name=f"posttop_{px}_{py}",
        )

    # ----------------------------------------------------------------- fences
    # front / back runs (6x1 fences)
    for fx, fy in [(2, 0), (8, 0), (2, 15), (8, 15)]:
        build.add(
            bl.Element("30077", bl.Color.REDDISH_BROWN),
            bl.Position(fx, fy, 1 / 3),
            name=f"fence_{fx}_{fy}",
        )
    # left / right runs (rotated to 1x6)
    for fx, fy in [(0, 2), (0, 8), (15, 2), (15, 8)]:
        build.add(
            bl.Element("30077", bl.Color.REDDISH_BROWN),
            bl.Position(fx, fy, 1 / 3),
            rotation=bl.Rotation.DEG_90,
            name=f"fence_{fx}_{fy}",
        )

    # -------------------------------------------------------------- shed walls
    # west / east walls (4x1, rotated to 1x4), 2-high
    for wx in (1, 8):
        wall = build.add(
            bl.brick(4, 1, color=bl.Color.REDDISH_BROWN),
            bl.Position(wx, 10, 1 / 3),
            rotation=bl.Rotation.DEG_90,
            name=("shed_west_wall" if wx == 1 else "shed_east_wall"),
        )
        build.stack(
            bl.brick(4, 1, color=bl.Color.REDDISH_BROWN),
            on=wall,
            rotation=bl.Rotation.DEG_90,
            name=("shed_west_wall2" if wx == 1 else "shed_east_wall2"),
        )
    # back wall (full 8 wide), 2-high
    for bx in (1, 5):
        wall = build.add(
            bl.brick(4, 1, color=bl.Color.REDDISH_BROWN),
            bl.Position(bx, 14, 1 / 3),
            name=f"shed_back_{bx}",
        )
        build.stack(
            bl.brick(4, 1, color=bl.Color.REDDISH_BROWN),
            on=wall,
            name=f"shed_back2_{bx}",
        )
    # front wall (2-high): x 1..5 brick, x 5..6 brick, door black x 6..8, x 8..9 brick
    for bx, col, bw in [(1, bl.Color.REDDISH_BROWN, 4), (5, bl.Color.REDDISH_BROWN, 1),
                       (6, bl.Color.BLACK, 2), (8, bl.Color.REDDISH_BROWN, 1)]:
        wall = build.add(
            bl.brick(bw, 1, color=col),
            bl.Position(bx, 9, 1 / 3),
            name=f"shed_front_{bx}",
        )
        build.stack(
            bl.brick(bw, 1, color=col),
            on=wall,
            name=f"shed_front2_{bx}",
        )

    # ------------------------------------------------------------------ roof
    roof_front = bl.fill_slope(
        (1, 9, 7 / 3), (9, 12, 13 / 3), toward=bl.Direction.FRONT,
        color=bl.Color.DARK_BROWN,
    )
    roof_back = bl.fill_slope(
        (1, 12, 7 / 3), (9, 15, 13 / 3), toward=bl.Direction.BACK,
        color=bl.Color.DARK_BROWN,
    )
    build.add(roof_front, bl.Position(1, 9, 7 / 3), name="roof_front")
    build.add(roof_back, bl.Position(1, 12, 7 / 3), name="roof_back")

    # ------------------------------------------------------------------ silo
    silo_base = build.add(
        bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY),
        bl.Position(9, 11, 1 / 3),
        name="silo_base",
    )
    silo_mid = build.stack(
        bl.Element("3941", bl.Color.LIGHT_BLUISH_GRAY),
        on=silo_base,
        name="silo_mid",
    )
    build.stack(
        bl.Element("3942c", bl.Color.WHITE), on=silo_mid, name="silo_cap"
    )

    # ------------------------------------------------------------------ pond
    pond = build.add(
        bl.plate(6, 6, color=bl.Color.TRANS_LIGHT_BLUE),
        bl.Position(9, 2, 1 / 3),
        name="pond",
    )
    for (px, py, col) in [
        (10, 6, bl.Color.BLUE),
        (11, 4, bl.Color.OPAL_TRANS_LIGHT_BLUE),
        (13, 5, bl.Color.BLUE),
        (12, 6, bl.Color.OPAL_TRANS_LIGHT_BLUE),
    ]:
        build.stack(
            bl.plate(1, 1, color=col),
            on=pond,
            offset=bl.Position(px - 9, py - 2, 0),
            name=f"droplet_{px}_{py}",
        )

    # ------------------------------------------------------------------ path
    for py in range(1, 9):
        build.add(
            bl.tile(2, 1, color=bl.Color.TAN),
            bl.Position(6, py, 1 / 3),
            name=f"path_{py}",
        )

    # ----------------------------------------------------ation <-- sculpture
    sc_base = build.add(
        bl.plate(4, 4, color=bl.Color.BLACK),
        bl.Position(1, 3, 1 / 3),
        name="sculpture_base",
    )
    sc_mid = build.stack(
        bl.Element("3941", bl.Color.ORANGE),
        on=sc_base,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="sculpture_mid",
    )
    sc_top = build.stack(
        bl.Element("3942c", bl.Color.GREEN),
        on=sc_mid,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="sculpture_top",
    )
    dome = bl.Element("6908", bl.Color.WHITE)
    build.connect(
        dome,
        dome.find_connector("antistud"),
        to=sc_top.find_connector("open_stud"),
        name="sculpture_dome",
    )

    # ------------------------------------------------------------------ tree
    build.add(
        bl.Element("2435", bl.Color.GREEN),
        bl.Position(13, 13, 1 / 3),
        name="tree",
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    leaves = build.flattened_placements
    tests.check(
        "scene has at least 60 parts", len(leaves) >= 60,
        f"got {len(leaves)} leaves",
    )
    tests.check(
        "pond present",
        any(p.content.color == bl.Color.TRANS_LIGHT_BLUE for p in leaves),
        "no transparent blue plate found",
    )
    tests.check(
        "shed roof present",
        sum(1 for p in leaves if p.content.color == bl.Color.DARK_BROWN) >= 8,
        f"got {sum(1 for p in leaves if p.content.color == bl.Color.DARK_BROWN)} dark brown parts",
    )
    tests.check(
        "tree present",
        any(p.content.ldraw_id == "2435" for p in leaves),
        "no plant tree pyramidal found",
    )
    tests.check(
        "path present",
        sum(1 for p in leaves if p.content.ldraw_id == "3069b") >= 8,
        f"got {sum(1 for p in leaves if p.content.ldraw_id == '3069b')} path tiles",
    )
    tests.check(
        "shed door present",
        any(
            p.content.color == bl.Color.BLACK and p.content.ldraw_id == "3004"
            for p in leaves
        ),
        "no 2x1 black door brick found",
    )
    return tests.report()
