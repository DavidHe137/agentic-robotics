import subprocess
import sys
import time
from multiprocessing.connection import Client, Listener
from pathlib import Path

from episode import Episode, name_of

IDLE_SECONDS = 7200
MODEL = "claude-opus-5-6"


def text(message):
    return "\n\n".join(f"(image file: {part.resolve()})" if isinstance(part, Path) else part for part in message)


def serve(out, level, seed):
    episode = Episode(level, seed, out, MODEL)
    result = None
    with Listener(str(out / "socket")) as listener:
        while not result:
            listener._listener._socket.settimeout(IDLE_SECONDS)
            with listener.accept() as connection:
                answer = connection.recv()
                if answer:
                    result = episode.act(answer[max(answer.rfind("```json"), 0):])
                connection.send(f"The episode is over: {result}." if result else text(episode.message()) if episode.record["turns"] else f"{episode.record['system']}\n\n{text(episode.message())}")


if __name__ == "__main__":
    root, level, seed = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    out = root / name_of(level) / f"{seed:03d}"
    if "--serve" in sys.argv:
        serve(out, level, seed)
        sys.exit()
    if not out.exists():
        root.mkdir(parents=True, exist_ok=True)
        with open(root / f"{level}-{seed}.log", "w") as log:
            server = subprocess.Popen([sys.executable, __file__, *sys.argv[1:4], "--serve"], stdout=log, stderr=log, start_new_session=True)
        while not (out / "socket").exists():
            if server.poll() is not None:
                sys.exit(f"The simulator stopped at the start. Read {log.name}.")
            time.sleep(0.2)
    answer = sys.stdin.read() if len(sys.argv) > 4 else ""
    try:
        with Client(str(out / "socket")) as connection:
            connection.send(answer)
            print(connection.recv())
    except (FileNotFoundError, ConnectionRefusedError):
        print("The episode is over.")
