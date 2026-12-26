import bricklayer as bl

def create_build():
    build = bl.LegoBuild()
    body = build.add(bl.Element("43936", bl.Color.DARK_GREEN), (0, 0, 0), name="body")
    hole = body.find_connector("pin_hole", facing=bl.Direction.BACK)
    print("chosen hole:", hole)
    head = build.connect(
        bl.Element("43746", bl.Color.DARK_GREEN),
        "pin",
        to=hole,
        name="head",
    )
    print("head placed at:", head.pose.translation)
    print("valid:", build.is_valid(), "components:", build.num_connected_components)
    return build

def run_tests():
    pass
