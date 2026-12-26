import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.minifig(
        head_id="3626bp01",
        torso_id="973",
        skin_color=bl.Color.YELLOW,
        torso_color=bl.Color.WHITE,
        leg_color=bl.Color.BLUE,
    )
    head = build.named("head")
    cap = bl.Element("93219", bl.Color.RED)
    build.connect(cap, "tube", to=head.find_connector("open_stud"), name="cap")

    # Rotate the finished figure 180 degrees about z so it faces the
    # default front (-y), then center it on the origin footprint.
    outer = bl.LegoBuild()
    outer.add(build, (0, 0, 0), rotation=bl.Rotation.DEG_180, name="fig")
    bb = outer.bounding_box
    outer = bl.translate(
        outer,
        (-(bb[0].x + bb[1].x) / 2, -(bb[0].y + bb[1].y) / 2, 0),
    )
    return outer


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    # Add a custom check for any measurable requirement, e.g.:
    tests.check("minifig is ~4 bricks tall", 3.5 <= build.bounding_box[1].z <= 4.75)
    tests.check("has red baseball cap", any(
        p.content.ldraw_id == "93219" for p in build.flattened_placements
    ))
    return tests.report()
