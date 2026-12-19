"""List Tinker checkpoints, or delete all except those whose path contains a KEEP id.
Usage: python ckpt.py OUT [push=...] list | delete keep=id1,id2"""
import json, sys
from pathlib import Path
import tinker

args = [a for a in sys.argv[2:] if not a.startswith("push=")]
mode = args[0]
keep = next((a.split("=", 1)[1].split(",") for a in args if a.startswith("keep=")), [])
only = next((a.split("=", 1)[1].split(",") for a in args if a.startswith("only=")), None)  # delete only these ids
keep_after = next((a.split("=", 1)[1] for a in args if a.startswith("keep_after=")), "9999")  # ISO time: keep newer ones
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rest = tinker.ServiceClient().create_rest_client()
cps, off = [], 0
while True:
    page = rest.list_user_checkpoints(limit=100, offset=off).result().checkpoints
    cps += page; off += len(page)
    if len(page) < 100:
        break
rows = []
for c in cps:
    d = c.model_dump(mode="json") if hasattr(c, "model_dump") else dict(c)
    path = d.get("tinker_path") or ""
    d["keep"] = any(k in path for k in keep) or str(d.get("time", "")) >= keep_after or (only is not None and not any(k in path for k in only))
    if mode == "delete" and not d["keep"]:
        try:
            rest.delete_checkpoint_from_tinker_path(path).result(timeout=60)
            d["deleted"] = True
        except Exception as exc:
            d["deleted"] = repr(exc)[:200]
    rows.append(d)
    print(json.dumps(d), flush=True)
try:
    print("storage", rest.get_current_checkpoint_storage_usage().result(), flush=True)
except Exception as exc:
    print("storage ERR", repr(exc)[:200])
with open(out / "checkpoints.jsonl", "w") as f:
    f.writelines(json.dumps(r) + "\n" for r in rows)
print("total", len(rows), "kept", sum(r["keep"] for r in rows), "deleted", sum(r.get("deleted") is True for r in rows))
