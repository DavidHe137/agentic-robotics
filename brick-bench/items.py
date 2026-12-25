import json
import os
import urllib.request
import zipfile
from pathlib import Path

HUB = "https://huggingface.co/datasets/Lumos-Jiateng/Brick-Composer-Data/resolve/main/"
ROWS = """Each row gives the components of the brick's local axis in world space:
    row 0 = brick local X axis expressed in world coordinates
    row 1 = brick local Y axis expressed in world coordinates
    row 2 = brick local Z axis expressed in world coordinates"""
COLUMNS = """Each column gives the components of the brick's local axis in world space (world = R @ local + translation):
    column 0 = brick local X axis expressed in world coordinates
    column 1 = brick local Y axis expressed in world coordinates
    column 2 = brick local Z axis expressed in world coordinates"""
DOWN = "positive goes DOWN  (LDraw uses a left-handed, Y-down system)."
HEIGHT = DOWN + """
    The images plot height upward and label it +Y, in the part render and in the current-state axes render.
    That plotted value is the negative of LDraw y: a point at height +16 on the tick labels has y = -16. X and Z tick labels need no change."""
ARROW = "green arrow = +Y (down)"
UP = "green arrow = up, which is LDraw -Y"


def load(folder):
    path = Path(folder) / "lf.zip"
    if not path.exists():
        urllib.request.urlretrieve(HUB + "LlamaFactory_data.zip", path)
    z = zipfile.ZipFile(path)
    out = {}
    for task in ("selection", "assembly"):
        for e in json.loads(z.read(f"data/Designer_supervision_{task}_testing.json")):
            step = "/".join(e["images"][0].split("/")[-3:-1])
            images = [p.split("BrickComposer/")[1].replace("simulator_visualization/part_simulation/", "") for p in e["images"]]
            out.setdefault(step, {})[task] = {"system": e["system"], "user": e["conversations"][0]["value"], "images": images}
    return {s: i for s, i in sorted(out.items()) if len(i) == 2}


def prompt(item, mode):
    if mode == "select":
        return item["selection"]
    a = dict(item["assembly"])
    if mode == "pose_fixed":
        for old, new, key in ((ROWS, COLUMNS, "system"), (DOWN, HEIGHT, "system"), (ARROW, UP, "user")):
            assert a[key].count(old) == 1
            a[key] = a[key].replace(old, new)
    return a
