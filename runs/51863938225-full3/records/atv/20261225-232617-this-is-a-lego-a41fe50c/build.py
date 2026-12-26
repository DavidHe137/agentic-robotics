import bricklayer as bl


def create_build():
    b = bl.LegoBuild()
    wheel_el = bl.Element("55981c02", bl.Color.BLACK)
    w = b.add(wheel_el, rotation=bl.Rotation.DEG_90)
    return b
