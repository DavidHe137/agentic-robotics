import base64
import io
import json
import sys
import webbrowser
from pathlib import Path

from PIL import Image

from agent import describe, parse_action
from env import Lift

FRAME_SIZE = 480
JPEG_QUALITY = 85


class FilmedLift(Lift):
    def __init__(self, seed):
        self.film = []
        super().__init__(seed)
        del self.film[:-1]

    def step(self, velocity):
        super().step(velocity)
        frame = Image.new("RGB", (2 * FRAME_SIZE, FRAME_SIZE))
        for column, image in enumerate(self.images(FRAME_SIZE)):
            frame.paste(image, (column * FRAME_SIZE, 0))
        jpeg = io.BytesIO()
        frame.save(jpeg, "JPEG", quality=JPEG_QUALITY)
        self.film.append("data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode())


def main():
    folder = Path(sys.argv[1])
    record = json.loads((folder / "episode.json").read_text())
    env = FilmedLift(record["seed"])
    for number, turn in enumerate(record["turns"], 1):
        if describe(env, number) != turn["observation"]:
            sys.exit(f"Replay differs from the recording at action {number}. Has env.py changed since the run?")
        turn["first_frame"] = len(env.film) - 1
        if "error" not in turn:
            delta, gripper = parse_action(turn["answer"])
            env.move(delta)
            env.set_gripper(gripper)
        turn["last_frame"] = len(env.film) - 1
    env.close()
    record |= {"name": str(folder), "film": env.film, "fps": env.sim.control_freq}
    template = Path(__file__).with_name("replay.html").read_text()
    page = folder / "replay.html"
    page.write_text(template.replace("RECORD_JSON", json.dumps(record).replace("</", "<\\/")))
    print(page)
    webbrowser.open(page.resolve().as_uri())


if __name__ == "__main__":
    main()
