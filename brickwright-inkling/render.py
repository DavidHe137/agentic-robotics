"""Render finished .ldr files from the front-right. Usage: render.py OUTDIR FILE.ldr..."""
import sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from brickwright.tools.rendering import _angle_array, _convert, _save_png
from brickwright.tools.software_rendering import angle_to_view_dir, angle_up


def one(job):
    src, out = job
    with tempfile.TemporaryDirectory() as d:
        glb = Path(d) / "m.glb"
        try:
            _convert(Path(src), glb)
            _save_png(_angle_array(glb, angle_to_view_dir(35, 25), angle_up(25)), Path(out) / (Path(src).stem + ".png"))
            return src, "ok"
        except Exception as exc:
            return src, repr(exc)[:200]


if __name__ == "__main__":
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(one, [(f, sys.argv[1]) for f in sys.argv[2:]]):
            print(*r)
