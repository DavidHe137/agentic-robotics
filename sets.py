"""Write our own small sets as LDraw files: sets.py FOLDER"""
import sys
from pathlib import Path

NUMBERS = {"brick 2x4": 3001, "brick 2x3": 3002, "brick 2x2": 3003, "brick 1x2": 3004, "brick 1x4": 3010, "plate 2x4": 3020, "plate 2x3": 3021, "plate 2x2": 3022, "plate 2x8": 3034, "plate 1x2": 3023,
           "tile 1x2": "3069b", "tile 2x2": "3068b", "tile 2x4": 87079, "side brick 1x2": 11211, "slope 2x4": 3037, "slope 2x2": 3039}
COLORS = {"red": 4, "blue": 1, "green": 2, "yellow": 14, "white": 15, "tan": 19}
FLAT = {0: (1, 0, 0, 0, 1, 0, 0, 0, 1), 90: (0, 0, 1, 0, 1, 0, -1, 0, 0), 180: (-1, 0, 0, 0, 1, 0, 0, 0, -1), 270: (0, 0, -1, 0, 1, 0, 1, 0, 0)}
# Each part: name, color, x and y of its center in studs, the height of its bottom in plates, turn in degrees
SETS = {
    "wall": [("brick 2x4", "red", x, 0, 0, 0) for x in (-4, 0, 4)] + [("brick 2x2", "blue", -5, 0, 3, 0), ("brick 2x4", "yellow", -2, 0, 3, 0), ("brick 2x4", "yellow", 2, 0, 3, 0), ("brick 2x2", "blue", 5, 0, 3, 0)]
            + [("brick 2x4", "green", x, 0, 6, 0) for x in (-4, 0, 4)],
    "floor": [("plate 2x4", color, x, 0, 0, 90) for x, color in ((-3, "red"), (-1, "white"), (1, "blue"), (3, "yellow"))] + [("plate 2x4", "green", x, y, 1, 0) for x in (-2, 2) for y in (-1, 1)],
    "tower": [("brick 2x4", color, 0, 0, 3 * n, 90 * (n % 2)) for n, color in enumerate(["red", "yellow", "blue", "green", "red", "yellow", "blue", "green"])],
    "sideways": [("brick 2x4", "red", 0, 0, 0, 0), ("side brick 1x2", "blue", -1, -0.5, 3, 0), ("tile 1x2 front", "yellow", -1, -1, 3, 0), ("side brick 1x2", "blue", 1, 0.5, 3, 180), ("tile 1x2 back", "yellow", 1, 1, 3, 0),
                 ("brick 2x4", "green", 0, 0, 6, 0)],
    "hanging": [("brick 2x2", "red", -3, 0, 0, 0), ("brick 2x2", "red", 3, 0, 0, 0), ("brick 2x2", "blue", -3, 0, 3, 0), ("brick 2x2", "blue", 3, 0, 3, 0), ("plate 2x8", "yellow", 0, 0, 6, 0), ("brick 2x2", "green", 0, 0, 3, 0)],
    "duck": [("plate 2x3", "red", 0.5, 0, 0, 0), ("brick 2x4", "yellow", 0, 0, 1, 0), ("brick 2x2", "yellow", 1, 0, 4, 0), ("plate 2x3", "red", 1.5, 0, 7, 0), ("brick 2x2", "yellow", 1, 0, 8, 0), ("slope 2x2", "yellow", -0.5, 0, 4, 90)],
    "house": [("brick 2x4", "red", x, y, 0, 0) for y in (-3, 3) for x in (-2, 2)] + [("brick 2x4", "red", -3, 0, 0, 90)] + [("brick 2x2", "white", 3, -1, 0, 0)]
             + [("brick 2x4", "red", -3, -2, 3, 90), ("brick 2x4", "red", -3, 2, 3, 90), ("brick 2x4", "red", 3, -2, 3, 90), ("brick 2x4", "red", 3, 2, 3, 90), ("brick 2x4", "white", 0, -3, 3, 0), ("brick 2x4", "white", 0, 3, 3, 0)]
             + [("plate 2x8", "blue", 0, y, 6, 0) for y in (-3, -1, 1, 3)] + [("plate 2x8", "green", x, 0, 7, 90) for x in (-3, -1, 1, 3)],
}


def line(part):
    name, color, x, y, bottom, turn = part
    side = name.split()[-1] if name.split()[-1] in ("front", "back") else None
    name = name.removesuffix(f" {side}")
    if side:  # a tile on the side studs of a side brick: its bottom touches the brick, its top looks to the front or the back
        away = -1 if side == "front" else 1
        rotation, spot = (1, 0, 0, 0, 0, away, 0, -away, 0), (20 * x, -(8 * bottom + 14), 20 * y + 8 * away)
    else:
        rotation, spot = FLAT[turn], (20 * x, -(8 * bottom + (24 if "brick" in name or "slope" in name else 8)), 20 * y)
    return " ".join(map(str, [1, COLORS[color], *spot, *rotation, f"{NUMBERS[name]}.dat"]))


if __name__ == "__main__":
    for name, parts in SETS.items():
        (Path(sys.argv[1]) / f"{name}.ldr").write_text("\n".join(map(line, parts)) + "\n")
