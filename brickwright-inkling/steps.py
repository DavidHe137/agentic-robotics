"""Compute build steps for a finished .ldr and draw them as one instruction sheet. Usage: steps.py IN.ldr OUT_PREFIX [PARTS_PER_STEP]

Each part added must connect to a part already placed. Among those the lowest goes first. A part is flagged as blocked if the
straight path from directly above it is taken by a part already placed. Hands, tilting and stability are not checked.
"""
import sys, tempfile
from itertools import combinations
from pathlib import Path

import numpy as np
from bricklayer import LegoBuild
from bricklayer.io.reader import from_ldraw
from bricklayer.io.writer import to_ldraw
from brickwright.tools.rendering import _angle_array, _convert
from brickwright.tools.software_rendering import angle_to_view_dir, angle_up
from PIL import Image, ImageDraw

src, prefix, per = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3


def box(p):
    lo, hi = LegoBuild([p]).bounding_box
    return np.array([float(v) for v in lo]), np.array([float(v) for v in hi])


def main():
    parts = list(from_ldraw(Path(src).read_text()).flattened_placements)
    boxes = [box(p) for p in parts]
    near = {i: set() for i in range(len(parts))}
    for i, j in combinations(range(len(parts)), 2):
        (a, b), (c, d) = boxes[i], boxes[j]
        if (a <= d + .3).all() and (c <= b + .3).all() and LegoBuild([parts[i], parts[j]]).is_connected():
            near[i].add(j); near[j].add(i)
    order, blocked, starts = [], [], 0
    left = set(range(len(parts)))
    while left:
        ready = [i for i in left if near[i] & set(order)]
        starts += not ready
        i = min(ready or left, key=lambda i: (round(boxes[i][0][2], 2), boxes[i][0][1], boxes[i][0][0]))
        lo, hi = boxes[i]
        if any((lo[:2] < boxes[j][1][:2] - .1).all() and (boxes[j][0][:2] < hi[:2] - .1).all() and boxes[j][0][2] >= hi[2] - .1 for j in order):
            blocked.append(i)
        order.append(i); left.remove(i)
    steps = [order[k:k + per] for k in range(0, len(order), per)]
    out = LegoBuild([parts[i] for i in order], steps=[min(k + per, len(order)) for k in range(0, len(order), per)])
    Path(prefix + "-steps.ldr").write_text(to_ldraw(out))
    tiles = []
    with tempfile.TemporaryDirectory() as d:
        for n in range(len(steps)):
            f, g = Path(d) / "s.ldr", Path(d) / "s.glb"
            f.write_text(to_ldraw(LegoBuild([parts[i] for s in steps[:n + 1] for i in s])))
            _convert(f, g)
            t = Image.fromarray(_angle_array(g, angle_to_view_dir(35, 25), angle_up(25))).convert("RGB")
            ImageDraw.Draw(t).text((14, 10), str(n + 1), fill="white", font_size=48)
            tiles.append(t)
    w, h = tiles[0].size
    cols = min(5, len(tiles))
    sheet = Image.new("RGB", (cols * w, -(-len(tiles) // cols) * h))
    for k, t in enumerate(tiles):
        sheet.paste(t, (k % cols * w, k // cols * h))
    sheet.save(prefix + "-steps.png")
    print(len(parts), "parts", len(steps), "steps; separate starts", starts, "; blocked from above", len(blocked))


if __name__ == "__main__":
    main()
