import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    DARK = bl.Color.DARK_BLUISH_GRAY
    LIGHT = bl.Color.LIGHT_BLUISH_GRAY
    WHITE = bl.Color.WHITE
    BROWN = bl.Color.REDDISH_BROWN
    CAP = bl.Color.DARK_BROWN

    # Feet / paws: two light-grey 2x2 rounds resting on the ground.
    left_foot = build.add(bl.Element("3941", LIGHT), bl.Position(-2, 0, 0), name="left_foot")
    right_foot = build.add(bl.Element("3941", LIGHT), bl.Position(0, 0, 0), name="right_foot")

    # Acorns: small round nuts tucked in each front paw (rest on the foot studs).
    build.stack(bl.Element("3062b", BROWN), on="left_foot", offset=bl.Position(0, 1, 0), name="acorn_left")
    build.stack(bl.Element("3062b", BROWN), on="right_foot", offset=bl.Position(1, 1, 0), name="acorn_right")

    # Acorn caps: dark cones snapped onto each acorn's top hollow stud.
    cone_cap = bl.Element("4589", CAP)
    cone_tube = cone_cap.find_connector("tube")
    for side in ("left", "right"):
        acorn = build.named(f"acorn_{side}")
        up = acorn.find_connector("open_stud", facing=bl.Direction.UP)
        build.connect(cone_cap, cone_tube, to=up, name=f"acorn_cap_{side}")

    # Body stack: dark -> light belly -> dark chest, centred over both feet.
    body = build.stack(bl.Element("3941", DARK), on="left_foot", offset=bl.Position(1, 0, 0), name="body")
    belly = build.stack(bl.Element("3941", LIGHT), on="body", name="belly")
    chest = build.stack(bl.Element("3941", DARK), on="belly", name="chest")

    # Head: two dark-grey SNOT bricks side by side, facing +y (front).
    head1 = build.stack(bl.Element("87087", DARK), on="chest", rotation=bl.Rotation.DEG_180,
                        offset=bl.Position(0, 1, 0), name="head1")
    head2 = build.stack(bl.Element("87087", DARK), on="chest", rotation=bl.Rotation.DEG_180,
                        offset=bl.Position(1, 1, 0), name="head2")

    # Ears: light-grey cones on each head stud.
    build.stack(bl.Element("4589", LIGHT), on="head1", name="ear_left")
    build.stack(bl.Element("4589", LIGHT), on="head2", name="ear_right")

    # Eyes: prominent white round discs mounted on the front hollow studs.
    plate = bl.Element("6141", WHITE)
    eye_tube = plate.find_connector("tube")
    for side, head_name in (("left", "head1"), ("right", "head2")):
        head = build.named(head_name)
        face = head.find_connector("open_stud", facing=bl.Direction.BACK)
        build.connect(plate, eye_tube, to=face, name=f"eye_{side}")

    # Tail: large bushy plume arching back from the back half of the chest --
    # two 2x2 rounds (4 studs wide) at the base, narrowing to a single centered
    # 2x2 round toward the tip, alternating dark/light along the way.
    tail = build.stack(bl.Element("3941", DARK), on="chest", offset=bl.Position(-1, -1, 0), name="tail")
    tail_b = build.stack(bl.Element("3941", DARK), on="chest", offset=bl.Position(1, -1, 0), name="tail_b")
    tail_l2 = build.stack(bl.Element("3941", LIGHT), on="tail", offset=bl.Position(0, -1, 0), name="tail_l2")
    tail_b2 = build.stack(bl.Element("3941", LIGHT), on="tail_b", offset=bl.Position(0, -1, 0), name="tail_b2")
    tail_l3 = build.stack(bl.Element("3941", DARK), on="tail_l2", offset=bl.Position(0, -1, 0), name="tail_l3")
    tail_b3 = build.stack(bl.Element("3941", DARK), on="tail_b2", offset=bl.Position(0, -1, 0), name="tail_b3")
    tail_l4 = build.stack(bl.Element("3941", LIGHT), on="tail_l3", offset=bl.Position(1, -1, 0), name="tail_l4")
    tail_l5 = build.stack(bl.Element("3941", DARK), on="tail_l4", offset=bl.Position(0, 0, 0), name="tail_l5")
    tail_l6 = build.stack(bl.Element("3941", LIGHT), on="tail_l5", offset=bl.Position(0, 0, 0), name="tail_l6")

    # Tail tuft: dark cone snapped onto the rear-left top stud of the left column.
    tail_final = build.named("tail_l6")
    top_studs = tail_final.find_connectors("stud", facing=bl.Direction.UP)
    rear_studs = [s for s in top_studs if s.position.y < 0]
    if rear_studs:
        tuft_stud = min(rear_studs, key=lambda s: (s.position.y, s.position.x))
    elif top_studs:
        tuft_stud = top_studs[0]
    else:
        tuft_stud = None
    if tuft_stud is not None:
        tuft = bl.Element("4589", DARK)
        build.connect(tuft, tuft.find_connector("tube"), to=tuft_stud, name="tail_tuft")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = build.list_elements()
    white_eyes = counts.get(bl.Element("6141", bl.Color.WHITE), 0)
    acorns = counts.get(bl.Element("3062b", bl.Color.REDDISH_BROWN), 0)
    ears = counts.get(bl.Element("4589", bl.Color.LIGHT_BLUISH_GRAY), 0)
    tests.check("two prominent white eyes", white_eyes == 2, f"white eye discs: {white_eyes}")
    tests.check("two small round objects (acorns)", acorns == 2, f"acorns: {acorns}")
    tests.check("two ears", ears == 2, f"ear cones: {ears}")
    tests.check("bushy tail rises well above the head",
                build.named("tail_l6").bounding_box[1].z > build.named("head1").bounding_box[1].z + 2,
                f"tail top z={build.named('tail_l6').bounding_box[1].z:.2f} vs head top z={build.named('head1').bounding_box[1].z:.2f}")
    tests.check("tall sitting squirrel silhouette",
                build.bounding_box[1].z >= 8,
                f"bounding z: {build.bounding_box[1].z:.2f}")
    tests.check("reasonable part count", build.brick_count >= 22, f"bricks: {build.brick_count}")
    return tests.report()
