import bricklayer as bl
from brickwright import TestContext


def create_build():
    """Return the orange blocky dragon/dinosaur LEGO build."""
    build = bl.LegoBuild()

    # Legs (4x 2x2 orange bricks)
    for x, y in [(-3, -2), (1, -2), (-3, 0), (1, 0)]:
        build.add(
            bl.brick(2, 2, color=bl.Color.ORANGE),
            (x, y, 0),
            name=f"leg_{x}_{y}",
        )

    # Body (4x 6x2 orange bricks)
    for x, y, z in [(-3, -2, 1), (-3, 0, 1), (-3, -2, 2), (-3, 0, 2)]:
        build.add(
            bl.brick(6, 2, color=bl.Color.ORANGE),
            (x, y, z),
            name=f"body_{x}_{y}_{z}",
        )

    # Neck (2x 2x2 orange bricks)
    build.add(bl.brick(2, 2, color=bl.Color.ORANGE), (-1, -2, 3), name="neck_low")
    build.add(bl.brick(2, 2, color=bl.Color.ORANGE), (-1, -2, 4), name="neck_top")

    # Head (4x 2x1 orange brick), 2x1 footprint shifted forward
    build.add(bl.brick(4, 2, color=bl.Color.ORANGE), (-2, -3, 5), name="head")

    # Tail stud-chain
    build.add(bl.brick(2, 2, color=bl.Color.ORANGE), (-1, 1, 3), name="tail1")
    build.add(bl.brick(2, 1, color=bl.Color.ORANGE), (-1, 2, 4), name="tail2")
    build.add(bl.brick(1, 1, color=bl.Color.ORANGE), (-1, 2, 5), name="tail3")

    # Tail bar + translucent flame at the rear
    tail_post = build.add(
        bl.Element("87087", bl.Color.ORANGE),
        (-1, 2, 6),
        rotation=bl.Rotation.DEG_90,
        name="tail_post",
    )
    bar = build.connect(
        bl.Element("61184", bl.Color.WHITE),
        "post",
        to=tail_post.find_connector("open_stud"),
        name="flame_bar",
    )
    build.connect(
        bl.Element("80519", bl.Color.TRANS_ORANGE),
        "clip",
        to=bar.find_connector("bar"),
        mounting=bl.Mounting(angle=-30, flip=True),
        name="flame",
    )

    # Amber eyes: 1x1 side-stud bricks with translucent orange plates in front
    for x, side in [(-2, "L"), (1, "R")]:
        eye = build.add(
            bl.Element("87087", bl.Color.ORANGE),
            (x, -3, 6),
            name=f"eye_{side}",
        )
        build.connect(
            bl.plate(1, 1, color=bl.Color.TRANS_ORANGE),
            "antistud",
            to=eye.find_connector("open_stud"),
            name=f"eye_plate_{side}",
        )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # Custom checks for the requested creature
    items = list(build.flattened_placements)

    tests.check("brick count at least 20", build.brick_count >= 20,
                f"brick_count={build.brick_count}")

    min_p, max_p = build.bounding_box
    tests.check("body spans at least 6 studs wide", (max_p.x - min_p.x) >= 6,
                f"width={max_p.x - min_p.x:.2f}")
    tests.check("creature spans at least 6 studs deep", (max_p.y - min_p.y) >= 6,
                f"depth={max_p.y - min_p.y:.2f}")
    tests.check("creature is at least 7 bricks tall", (max_p.z - min_p.z) >= 7,
                f"height={max_p.z - min_p.z:.2f}")

    flames = [p for p in items if str(p.content.ldraw_id) == "80519"]
    tests.check("one translucent orange flame at the rear",
                len(flames) >= 1 and flames[0].content.color == bl.Color.TRANS_ORANGE,
                f"flames={len(flames)}")

    amber_eyes = [p for p in items
                  if p.content.spec.category == "Plate"
                  and p.content.color == bl.Color.TRANS_ORANGE]
    tests.check("two amber eye plates", len(amber_eyes) == 2,
                f"amber_eyes={len(amber_eyes)}")

    posts = [p for p in items if str(p.content.ldraw_id) == "87087"]
    tests.check("three side-stud posts (2 eyes + tail)", len(posts) == 3,
                f"posts={len(posts)}")

    bars = [p for p in items if str(p.content.ldraw_id) == "61184"]
    tests.check("technic bar carries the flame", len(bars) == 1, f"bars={len(bars)}")

    return tests.report()
