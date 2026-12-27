"""The real shape of studs and holes, for contact without a rule. The unit is one stud pitch (8 mm for a real part)."""
import numpy as np

from studs import hole_points

RADIUS, HEIGHT = 0.3, 0.225  # of a stud, from the CAD files of LDraw
OVERLAP = 0.005  # a stud is larger than its hole by this much at each point (0.04 mm for a real part, from measured studs)
RIM = 0.025  # the slanted edge on top of a stud. No source gives its size.
DEPTH = 0.24  # of a hole
# The studs touch only the walls and tubes of a hole. With OVERLAP, these values give about the push of the stud law.
STUD = dict(contype=2, conaffinity=0, friction=[0.2, 0, 0], condim=3, priority=3, solref=[0.006, 1], solimp=[0.9, 0.9, 0.001, 0.5, 2])
HOLE = dict(contype=0, conaffinity=2)


def stud():
    """The corner points of a stud."""
    angles = np.linspace(0, 2 * np.pi, 33)[:-1]
    ring = np.c_[np.cos(angles), np.sin(angles), 0 * angles]
    return np.concatenate([ring * radius + [0, 0, z] for radius, z in ((RADIUS, 0), (RADIUS, HEIGHT - RIM), (RADIUS - RIM, HEIGHT))])


def holes(sockets):
    """The walls (center and half size) and the tubes (center and radius) below a part."""
    cells = np.round(sockets[:, :2] - sockets[0, :2]).astype(int).tolist()
    have, walls, tubes = set(map(tuple, cells)), [], {}
    inner, outer = RADIUS - OVERLAP, 0.49
    for (x, y), socket, sides in zip(cells, sockets, hole_points(cells)):
        for a, b in np.sign(sides.round(6)).astype(int).tolist():
            way = np.array([a, b])
            if a and b or (x + a, y + b) in have:  # a tube between four studs, or a pin between two studs
                tubes[tuple(socket[:2] + way / 2)] = np.linalg.norm(way) / 2 - RADIUS + OVERLAP
            else:
                walls.append((socket[:2] + way * (inner + outer) / 2, np.where(way, (outer - inner) / 2, 0.5)))
    return walls, tubes
