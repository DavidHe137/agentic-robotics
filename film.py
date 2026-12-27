import json
import multiprocessing
import subprocess
import sys
from pathlib import Path

from replay import rerun

WORKERS = 4
EPISODES_PER_WORKER = 5


def save_film(folder):
    try:
        record, film = rerun(folder)
    except ValueError as error:
        return error
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(record["fps"]), "-i", "-",
         "-vf", "scale=640:-2", "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", "-crf", "28",
         "-g", str(record["fps"]), "-movflags", "+faststart", folder / "film.mp4"],
        input=b"".join(film), check=True,
    )
    (folder / "episode.json").write_text(json.dumps(record, indent=1))
    return folder


if __name__ == "__main__":
    folders = sorted(path.parent for path in Path(sys.argv[1]).glob("*/episode.json"))
    with multiprocessing.Pool(WORKERS, maxtasksperchild=EPISODES_PER_WORKER) as pool:
        for result in pool.imap_unordered(save_film, folders):
            print(result, flush=True)
