import bricklayer as bl

from brickwright import TestContext


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    figure = bl.minifig(
        skin_color=bl.Color.YELLOW,   # yellow head and hands
        torso_color=bl.Color.WHITE,   # plain white torso
        leg_color=bl.Color.BLUE,      # blue legs
        headwear_id="93219",          # baseball cap
        headwear_color=bl.Color.RED,  # red baseball cap
    )
    build.add(figure, (0, 0, 0), rotation=bl.Rotation.DEG_180)
    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("minifigure has 10 parts", build.brick_count == 10, f"brick_count={build.brick_count}")
    flattened = bl.flatten(build)
    elements = flattened.list_elements()
    cap = [e for e in elements if "Cap" in e.spec.name]
    torso = [e for e in elements if "Torso" in e.spec.name]
    head = [e for e in elements if "Head" in e.spec.name]
    legs = [e for e in elements if "Leg" in e.spec.name or "Hips" in e.spec.name]
    hands = [e for e in elements if "Hand" in e.spec.name]
    total_hands = sum(elements[e] for e in hands)
    tests.check("red baseball cap present", len(cap) == 1 and cap[0].color == bl.Color.RED, f"caps={[(e.spec.name, e.color) for e in cap]}")
    tests.check("yellow head and two yellow hands", len(head) == 1 and head[0].color == bl.Color.YELLOW and total_hands == 2 and all(h.color == bl.Color.YELLOW for h in hands), f"head={head}, hands={hands}")
    tests.check("plain white torso", len(torso) == 1 and torso[0].color == bl.Color.WHITE, f"torso={torso}")
    tests.check("blue legs", len(legs) >= 3 and all(l.color == bl.Color.BLUE for l in legs), f"legs={[(l.spec.name, l.color) for l in legs]}")
    return tests.report()
