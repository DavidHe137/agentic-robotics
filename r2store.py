import gzip, json, os, subprocess, sys, tempfile
from pathlib import Path

import boto3
import numpy as np

BUCKET = os.environ.get("R2_BUCKET", "agentic-robotics")
CAP_BYTES = 8 * 1024**3
S3 = boto3.client("s3", endpoint_url=os.environ["R2_ENDPOINT"].strip(), region_name="auto",
                  aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"].strip(),
                  aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"].strip())
USED = None


def used_bytes():
    total, token = 0, None
    while True:
        r = S3.list_objects_v2(Bucket=BUCKET, **({"ContinuationToken": token} if token else {}))
        total += sum(o["Size"] for o in r.get("Contents", []))
        if not r.get("IsTruncated"):
            return total
        token = r["NextContinuationToken"]


def put(key, body, content_type="application/octet-stream"):
    global USED
    if USED is None:
        USED = used_bytes()
    if USED + len(body) > CAP_BYTES:
        raise RuntimeError(f"R2 bucket at {USED / 1024**3:.2f} GB; refusing {key} to stay under the {CAP_BYTES / 1024**3:.0f} GB cap")
    S3.put_object(Bucket=BUCKET, Key=key, Body=body, ContentType=content_type)
    USED += len(body)


def keyframes_mp4(frames, fps=2):
    rows = [np.concatenate([np.asarray(im.convert("RGB") if hasattr(im, "convert") else im, np.uint8) for im in step], 1) for step in frames]
    h, w = rows[0].shape[:2]
    with tempfile.NamedTemporaryFile(suffix=".mp4") as t:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", t.name], input=b"".join(r.tobytes() for r in rows), check=True)
        return Path(t.name).read_bytes()


def put_episode(prefix, row, frames=None):
    put(f"{prefix}/episode.jsonl.gz", gzip.compress((json.dumps(row) + "\n").encode()), "application/gzip")
    if frames:
        put(f"{prefix}/keyframes.mp4", keyframes_mp4(frames), "video/mp4")


def upload_dir(local, prefix):
    for f in sorted(Path(local).rglob("*")):
        if f.is_file():
            rel = f.relative_to(local).as_posix()
            if f.suffix == ".jsonl":
                put(f"{prefix}/{rel}.gz", gzip.compress(f.read_bytes()), "application/gzip")
            else:
                put(f"{prefix}/{rel}", f.read_bytes())
            print("r2", f"{prefix}/{rel}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "du":
        print(f"{used_bytes() / 1024**3:.3f} GB of {CAP_BYTES / 1024**3:.0f} GB")
    elif sys.argv[1] == "up":
        upload_dir(sys.argv[2], sys.argv[3])
