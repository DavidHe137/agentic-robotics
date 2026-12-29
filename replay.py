import base64
import io
import json
import sys
import webbrowser
from pathlib import Path

from PIL import Image

from env import TABLES, Env, describe, parse_action

FRAME_SIZE = 480
JPEG_QUALITY = 85


class FilmedEnv(Env):
    def __init__(self, task, seed, table):
        self.film = []
        super().__init__(task, seed, table)
        del self.film[:-1]

    def step(self, velocity, spin):
        super().step(velocity, spin)
        frame = Image.new("RGB", (2 * FRAME_SIZE, FRAME_SIZE))
        for column, image in enumerate(self.images(FRAME_SIZE)):
            frame.paste(image, (column * FRAME_SIZE, 0))
        jpeg = io.BytesIO()
        frame.save(jpeg, "JPEG", quality=JPEG_QUALITY)
        self.film.append(jpeg.getvalue())


def rerun(folder):
    record = json.loads((folder / "episode.json").read_text())
    env = FilmedEnv(record["task"], record["seed"], record.get("table", TABLES[0]))
    record["fps"] = env.sim.control_freq
    for number, turn in enumerate(record["turns"], 1):
        if describe(env, number, record.get("position", True)) != turn["observation"]:
            raise ValueError(f"{folder} differs from the recording at action {number}. Has env.py changed since the run?")
        turn["first_frame"] = len(env.film) - 1
        if "error" not in turn:
            delta, spin, gripper = parse_action(turn["answer"], record.get("step"))
            env.move(delta, spin)
            env.set_gripper(gripper)
        turn["last_frame"] = len(env.film) - 1
    env.close()
    return record, env.film


def replay(folder):
    record, film = rerun(folder)
    record["name"] = str(folder)
    record["film"] = ["data:image/jpeg;base64," + base64.b64encode(jpeg).decode() for jpeg in film]
    template = Path(__file__).with_name("replay.html").read_text()
    page = folder / "replay.html"
    page.write_text(template.replace("RECORD_JSON", json.dumps(record).replace("</", "<\\/")))
    print(page)
    webbrowser.open(page.resolve().as_uri())


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
