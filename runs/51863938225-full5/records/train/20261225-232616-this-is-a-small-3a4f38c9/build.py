import bricklayer as bl


def create_build():
    build = bl.LegoBuild()
    b = build.add(bl.Element("6259", bl.Color.YELLOW))
    b2 = build.add(bl.Element("30367c", bl.Color.BLACK), relative_to=b, anchor=bl.Anchor.CENTER, target_anchor=bl.Anchor.CENTER)
    return build


def run_tests():
    return None
