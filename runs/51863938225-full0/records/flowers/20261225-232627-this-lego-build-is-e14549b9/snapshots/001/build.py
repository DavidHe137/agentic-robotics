import bricklayer as bl

def create_build():
    b = bl.LegoBuild()
    b.add(bl.Element("3741ac06", bl.Color.WHITE), position=(0,0,0), name="stemA")
    b.add(bl.Element("3741ac04", bl.Color.WHITE), position=(4,0,0), name="stemB")
    b.add(bl.Element("3741ac05", bl.Color.WHITE), position=(8,0,0), name="stemC")
    b.add(bl.Element("3741a", bl.Color.GREEN), position=(12,0,0), name="stemD")
    b.add(bl.Element("3742", bl.Color.WHITE), position=(0,4,0), name="fl")
    b.add(bl.Element("4728", bl.Color.WHITE), position=(4,4,0), name="fl2")
    b.add(bl.Element("2682a", bl.Color.GREEN), position=(8,4,0), name="leaf")
    b.add(bl.Element("15279", bl.Color.GREEN), position=(12,4,0), name="grass")
    return b

def run_tests():
    from brickwright import TestContext
    return TestContext(create_build()).report()
