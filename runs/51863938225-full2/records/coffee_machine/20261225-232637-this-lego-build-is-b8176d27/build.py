import bricklayer as bl
from brickwright import TestContext

def create_build():
    b = bl.LegoBuild()
    b.add(bl.Element("98100", bl.Color.WHITE), bl.Position(0, 0, 0), bl.Rotation.DEG_0)
    b.add(bl.Element("49309", bl.Color.WHITE), bl.Position(4, 0, 0), bl.Rotation.DEG_0)
    return b

def run_tests():
    return TestContext(create_build()).report()
