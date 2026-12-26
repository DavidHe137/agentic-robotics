import bricklayer as bl
from bricklayer import Pose, Position, rotation_about, Vec3

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`.

    A small stylized steam locomotive in yellow and black:

    - black 4x4 deck (rule plate, the locomotive chassis)
    - yellow 2x2 round brick boiler across the front half of the deck
    - black 2x2 truncated cone smokestack towering above the roof line
    - two black 2x2 cab posts and a yellow flat 4x2 cab roof
    - four black 2x2 round axle-hole wheels on two gray axles
      (front and rear wheelsets), wheels flush on the ground.
    """
    C = bl.Color
    build = bl.LegoBuild()

    # Chassis: black 4x4 stud deck, elevated so the wheels can sit below it.
    deck = build.add(bl.plate(4, 4, C.BLACK), Position(0, 0, 1.667))

    # Yellow rounded boiler, front row only (y 0..2), centered across x.
    boiler = build.stack(
        bl.Element("3941", C.YELLOW),
        on=deck,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        offset=Position(0, -1.0, 0),
    )

    # Black cone smokestack, prominent above the roof line.
    build.stack(
        bl.Element("98100", C.BLACK),
        on=boiler,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
    )

    # Cab posts (left and right), each 2x2x1, sitting on the deck rear half.
    post1 = build.add(bl.brick(2, 2, color=C.BLACK), Position(0, 2, 2.0))
    build.add(bl.brick(2, 2, color=C.BLACK), Position(2, 2, 2.0))

    # Yellow flat 4x2 roof spanning both posts.
    build.stack(
        bl.plate(4, 2, C.YELLOW),
        on=post1,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        offset=Position(1.0, 0, 0),
    )

    # Wheels: 2x2 round plates with axle holes, laid on their side like
    # wheels on two axles (front row y=1, rear row y=3).
    rot_y = rotation_about(Vec3(0, 1, 0), 90)
    for row in (1.0, 3.0):
        build.add_raw(
            bl.Element("4032a", C.BLACK),
            Pose(rotation=rot_y, translation=Position(-0.30, row, 0.833)),
        )
        build.add_raw(
            bl.Element("4032a", C.BLACK),
            Pose(rotation=rot_y, translation=Position(3.70, row, 0.833)),
        )
        build.add_raw(
            bl.Element("32073", C.LIGHT_BLUISH_GRAY),
            Pose(translation=Position(2.0, row, 0.833)),
        )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    # Connected components: the stud-stacked frame (deck + boiler + smokestack
    # + posts + roof) and the two side-mounted wheelsets. The wheelsets mate
    # the wheels to their axles via axle holes, which is why the frame itself
    # stays a face-contact (resting) connection, not a connector mate.
    tests.check_connected(expected_components=3)

    counts = dict(build.list_elements())
    wheels = sum(n for el, n in counts.items() if el.ldraw_id == "4032a")
    axles = sum(n for el, n in counts.items() if el.ldraw_id == "32073")
    stacks = sum(n for el, n in counts.items() if el.ldraw_id == "98100")
    boiler = sum(n for el, n in counts.items() if el.ldraw_id == "3941")
    posts = sum(n for el, n in counts.items() if el.ldraw_id == "3003")
    yellows = sum(n for el, n in counts.items() if el.color == bl.Color.YELLOW)
    blacks = sum(n for el, n in counts.items() if el.color == bl.Color.BLACK)

    tests.check("four black wheels", wheels == 4, f"found {wheels}")
    tests.check("two gray axles", axles == 2, f"found {axles}")
    tests.check("single 2x2 smokestack", stacks == 1, f"found {stacks}")
    tests.check("single rounded boiler", boiler == 1, f"found {boiler}")
    tests.check("two black cab posts", posts == 2, f"found {posts}")
    tests.check("yellow body panels", yellows >= 2, f"found {yellows}")
    tests.check("black accents + wheels", blacks >= 6, f"found {blacks}")
    height = build.bounding_box[1].z - build.bounding_box[0].z
    tests.check("locomotive ~4 bricks tall", abs(height - 4.167) < 0.35, f"height {height:.2f}")
    tests.check("brick budget of a small model", build.brick_count >= 12, f"{build.brick_count} parts")
    return tests.report()
