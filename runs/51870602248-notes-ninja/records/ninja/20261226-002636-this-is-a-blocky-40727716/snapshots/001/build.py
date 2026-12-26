import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    fig = bl.minifig(
        head_id="3626cpb1",          # white headband, determined
        torso_id="973",
        torso_color=bl.Color.REDDISH_BROWN,
        skin_color=bl.Color.YELLOW,
        arm_color=bl.Color.BLACK,
        hand_color=bl.Color.YELLOW,
        leg_color=bl.Color.BLACK,
        hips_color=bl.Color.BLACK,
        pose=bl.MinifigPose(head=12, left_arm=-45, right_arm=75, left_leg=55, right_leg=-40),
    )
    placed_fig = build.add(fig, (0, 0, 0), name="ninja")

    # attach a throwing star to the forward-punching (right) hand
    right_hand = None
    for p in placed_fig.flattened_placements:
        if "Hand" in p.content.spec.name and p.pose.translation.x < 0:
            right_hand = p
            break
    assert right_hand is not None
    star = bl.Element("93058", bl.Color.CHROME_SILVER)
    grip = star.find_connector("bar")
    build.connect(star, grip, to=right_hand.find_connector("clip"), name="shuriken")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
