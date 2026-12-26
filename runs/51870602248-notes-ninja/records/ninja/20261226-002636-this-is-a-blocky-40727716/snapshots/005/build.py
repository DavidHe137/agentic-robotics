import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    fig = bl.minifig(
        head_id="3626cpb1",          # white headband, determined
        torso_id="973",
        torso_color=bl.Color.REDDISH_BROWN,
        bodywear_id="15619",
        bodywear_color=bl.Color.BLACK,
        skin_color=bl.Color.YELLOW,
        arm_color=bl.Color.BLACK,
        hand_color=bl.Color.YELLOW,
        leg_color=bl.Color.BLACK,
        hips_color=bl.Color.BLACK,
        pose=bl.MinifigPose(head=15, left_arm=-45, right_arm=50, left_leg=65, right_leg=-45),
    )
    placed_fig = build.add(fig, (0, 0, 0), name="ninja")

    # attach a throwing star to the forward-punching (right) hand
    hands = [p for p in build.flattened_placements if "Hand" in p.content.spec.name]
    right_hand = min(hands, key=lambda p: p.pose.translation.x)
    assert right_hand is not None
    star = bl.Element("93058", bl.Color.PEARL_SILVER)
    grip = star.find_connector("bar", facing=bl.Direction.DOWN)
    build.connect(star, grip, to=right_hand.find_connector("clip"), name="shuriken")

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    return tests.report()
