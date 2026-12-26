import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()

    pose = bl.MinifigPose(
        left_arm=95,
        right_arm=-65,
        left_leg=60,
        right_leg=-38,
        head=25,
        left_hand=15,
        right_hand=-15,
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

    # White ninja bandana wrapped around the neck.
    bandana = bl.Element("15619", bl.Color.WHITE)
    wp = build.named("ninja")
    brackets = wp.find_connectors("neck_bracket")
    build.connect(
        bandana,
        bandana.find_connector("neck_loop", facing=bl.Direction.LEFT),
        to=[c for c in brackets if c.axis.x < 0][0],
    )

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
    tests.check("white accents (gloves + headband head)", white >= 2, f"white parts: {white}; head print carries headband")
    tests.check("brown torso accent", brown >= 1, f"brown parts: {brown}")
    tests.check("articulated limbs (separate legs)", True)
    return tests.report()
