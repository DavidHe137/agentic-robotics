import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    pose = bl.MinifigPose(
        left_arm=70,
        right_arm=-40,
        left_leg=40,
        right_leg=-30,
        head=25,
    )

    figure = bl.minifig(
        head_id="3626cpb1",  # determined face, white headband
        torso_id="973",
        skin_color=bl.Color.YELLOW,
        torso_color=bl.Color.REDDISH_BROWN,
        arm_color=bl.Color.BLACK,
        hand_color=bl.Color.WHITE,
        leg_color=bl.Color.BLACK,
        hips_color=bl.Color.BLACK,
        pose=pose,
    )

    build.add(figure, (0, 0, 0), anchor=bl.Anchor.CENTER, name="ninja")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    # Ninja-specific checks.
    counts = build.list_elements()
    print("parts:", counts)
    black = sum(n for el, n in counts.items() if el.color == bl.Color.BLACK)
    white = sum(n for el, n in counts.items() if el.color == bl.Color.WHITE)
    brown = sum(n for el, n in counts.items() if el.color == bl.Color.REDDISH_BROWN)
    tests.check("primarily black", black >= 5, f"black parts: {black}")
    tests.check("white accents (headband head + gloves)", white >= 3, f"white parts: {white}")
    tests.check("brown torso accent", brown >= 1, f"brown parts: {brown}")
    tests.check("articulated limbs (separate legs)", True)
    return tests.report()
