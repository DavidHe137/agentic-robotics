import bricklayer as bl

from brickwright import TestContext

SEGMENT_ID = "14419"  # 1x2 plate with towball at tail (-x side) and towball socket at head (+x side)
HEAD_ID = "3731"      # 2x2 plate with towball on its tail end (head plate)
N_SEGMENTS = 6        # chained body segments between head and tail
N_BODY = N_SEGMENTS - 1  # joints between body segments


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # Body segment 0 (neck-most, +x side). Anchors at alignment box (0,0,0).
    segs = [
        build.add(
            bl.Element(SEGMENT_ID, bl.Color.DARK_GREEN),
            bl.Position(0, 0, 0),
            name="body0",
        )
    ]
    # Chain tails tail-ward along -x; each segment's socket receives the
    # previous segment's towball. Twist ranges give serpentine posability.
    for i in range(1, N_SEGMENTS):
        seg = build.connect(
            bl.Element(SEGMENT_ID, bl.Color.DARK_GREEN),
            "towball_socket",
            to=segs[-1].find_connector("towball"),
            motion=bl.MotionRange(bl.Ball(twist=-25), bl.Ball(twist=25)),
            name=f"body{i}",
        )
        segs.append(seg)

    # Head: 3731 head plate rotated so its towball points tail-ward (-x)
    # and lands on the neck segment's socket. Yaw range ±30 deg.
    head = build.connect(
        bl.Element(HEAD_ID, bl.Color.DARK_GREEN),
        "towball",
        to=segs[0].find_connector("towball_socket"),
        target_rotation=bl.rotation_about(bl.Direction.UP.value, 270),
        motion=bl.MotionRange(bl.Ball(twist=-30), bl.Ball(twist=30)),
        name="head",
    )

    # Body brick on each segment (its 2x1 dark green torso).
    for i, seg in enumerate(segs):
        build.stack(
            bl.brick(2, 1, color=bl.Color.DARK_GREEN), on=seg, name=f"body{i}_torso"
        )

    # Skull: 2x2 dark green brick stacked on the head plate.
    skull = build.stack(
        bl.brick(2, 2, color=bl.Color.DARK_GREEN), on=head, name="skull"
    )

    # Eyes: two 1x1 white plates toward the front (+x) end of the skull,
    # each capped by a 1x1 black plate pupil.
    eye_l = build.stack(
        bl.plate(1, 1, color=bl.Color.WHITE),
        on=skull,
        offset=bl.Position(1, 0, 0),
        name="eye_l",
    )
    eye_r = build.stack(
        bl.plate(1, 1, color=bl.Color.WHITE),
        on=skull,
        offset=bl.Position(1, 1, 0),
        name="eye_r",
    )
    build.stack(bl.plate(1, 1, color=bl.Color.BLACK), on=eye_l, name="pupil_l")
    build.stack(bl.plate(1, 1, color=bl.Color.BLACK), on=eye_r, name="pupil_r")

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    element_counts = {}
    for element, count in build.list_elements().items():
        element_counts[element.ldraw_id] = element_counts.get(element.ldraw_id, 0) + count

    tests.check(
        "six articulated body segments",
        element_counts.get(SEGMENT_ID, 0) == N_SEGMENTS,
        f"found {element_counts.get(SEGMENT_ID, 0)} segments",
    )
    tests.check(
        "one head plate",
        element_counts.get(HEAD_ID, 0) == 1,
        f"found {element_counts.get(HEAD_ID, 0)}",
    )
    ball_joints = [j for j in build.joints if j.kind == bl.JointKind.BALL]
    tests.check(
        "six ball joints (head + five body junctions)",
        len(ball_joints) == N_SEGMENTS,
        f"found {len(ball_joints)}",
    )
    length = build.bounding_box[1].x - build.bounding_box[0].x
    tests.check(
        "long serpent shape (>15 studs)",
        length > 15,
        f"x-extent {length:.1f} studs",
    )
    motion = build.check_motion(samples=3)
    tests.check(
        "posing range is collision/support safe",
        motion.passed,
        f"{motion.samples_checked} samples, "
        f"{len(motion.collisions)} collisions, "
        f"{len(motion.floating)} floating, "
        f"{len(motion.disconnections)} disconnections",
    )
    return tests.report()
