import argparse
import base64
import functools
import io
import json
import queue
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from env import METERS_PER_UNIT, TABLES, TASKS, Env, describe

IMAGE_SIZE = 480
JPEG_QUALITY = 85
SLOW = 0.25
# Each key adds to (x, y, z, tilt about x, tilt about y, spin). In the front image, +x points down and +y points right.
KEYS = {
    "KeyW": (-1, 0, 0, 0, 0, 0), "KeyS": (1, 0, 0, 0, 0, 0), "KeyA": (0, -1, 0, 0, 0, 0), "KeyD": (0, 1, 0, 0, 0, 0),
    "ArrowUp": (0, 0, 1, 0, 0, 0), "ArrowDown": (0, 0, -1, 0, 0, 0), "KeyQ": (0, 0, 0, 0, 0, 0.5), "KeyE": (0, 0, 0, 0, 0, -0.5),
    "KeyI": (0, 0, 0, 0, 0.25, 0), "KeyK": (0, 0, 0, 0, -0.25, 0), "KeyJ": (0, 0, 0, -0.25, 0, 0), "KeyL": (0, 0, 0, 0.25, 0, 0),
}
# These tasks are only for teleoperation. tasks.json holds the tasks that Inkling gets.
TASKS.update({
    "NutAssembly": {"goal": "put each nut over the peg of the same shape and let go", "surface_height": 0.82},
    "PickPlace": {
        "goal": "put each object in its compartment of the right bin: milk far left, bread near left, cereal far right, can near right",
        "surface_height": 0.82,
    },
    "ToolHang": {"goal": "stand the hook frame in the base, then hang the tool on the hook", "surface_height": 0.8},
})


class Handler(BaseHTTPRequestHandler):
    def __init__(self, page, requests, *args):
        self.page, self.requests = page, requests
        super().__init__(*args)

    def reply(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply("text/html", self.page)

    def do_POST(self):
        answer = queue.Queue()
        self.requests.put((json.loads(self.rfile.read(int(self.headers["Content-Length"]))), answer))
        self.reply("application/json", json.dumps(answer.get()).encode())

    def log_message(self, *args):
        pass


def jpeg_url(image):
    jpeg = io.BytesIO()
    image.save(jpeg, "JPEG", quality=JPEG_QUALITY)
    return "data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode()


def drive(env, held, pressed, follow):
    if "Space" in pressed:
        env.gripper = "close" if env.gripper == "open" else "open"
    command = sum((np.array(KEYS[key]) for key in {*held, *pressed} if key in KEYS), np.zeros(6))
    if "ShiftLeft" in held or "ShiftRight" in held:
        command *= SLOW
    if follow == "wrist":
        turned = env.rotation() @ env.start.T
        command = np.concatenate([turned @ command[:3], turned @ command[3:]])
    # A turn or tilt alone pushes the tool point away, so pull it back to its position before the rotation.
    if command[3:].any() and not command[:3].any():
        command[:3] = np.clip((env.hold - env.tool()) / METERS_PER_UNIT, -1, 1)
    else:
        env.hold = env.tool()
    env.step(command[:3], command[5], command[3:5])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", default="Lift", choices=TASKS)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--table", default=TABLES[0], choices=TABLES)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    options = {
        "goals": {task: TASKS[task]["goal"] for task in TASKS}, "tables": TABLES,
        "task": args.task, "table": args.table, "seed": args.seed,
    }
    page = Path(__file__).with_name("teleop.html").read_text().replace("OPTIONS", json.dumps(options))

    # The simulator can render only on the main thread, so the server thread passes each request to it.
    requests = queue.Queue()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), functools.partial(Handler, page.encode(), requests))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{args.port}"
    print(f"{url} (stop with Ctrl+C)")
    webbrowser.open(url)

    env = None
    while True:
        keys, answer = requests.get()
        if keys["load"]:
            if env:
                env.close()
            env = Env(**keys["load"])
            env.hold = env.tool()
            steps = 0
        drive(env, keys["held"], keys["pressed"], keys["follow"])
        steps += 1
        front, wrist = env.images(IMAGE_SIZE)
        answer.put({
            "front": jpeg_url(front), "wrist": jpeg_url(wrist), "success": env.success,
            "state": describe(env, steps).replace("Action", "Step", 1),
        })


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
