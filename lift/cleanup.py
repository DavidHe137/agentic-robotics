"""Delete every Tinker checkpoint of the DAgger thread's own training runs (none is a best model)."""
import json
import sys
from pathlib import Path

import tinker

RUNS = ["66049e8a-6b6b-56e0-bb83-848b474f3ba6", "ce061e59-84c2-57c0-8f29-6592ba5ecad4",
        "1fb1c3fa-d789-5715-bcbf-ad335a57a453", "8fbbe64c-cb81-5eed-b63f-f7f0745ebb85"]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
rc = tinker.ServiceClient().create_rest_client()
log = []
for run in RUNS:
    for rid in (f"{run}:train:0", run):
        try:
            cks = rc.list_checkpoints(rid).result(timeout=120).checkpoints
            break
        except Exception as exc:
            log.append({"run": rid, "list_error": repr(exc)[:200]})
            cks = []
    for c in cks:
        path = getattr(c, "tinker_path", None)
        try:
            rc.delete_checkpoint_from_tinker_path(path).result(timeout=120)
            log.append({"deleted": path})
        except Exception as exc:
            log.append({"path": path, "delete_error": repr(exc)[:200]})
try:
    log.append({"storage": str(rc.get_current_checkpoint_storage_usage().result(timeout=120))[:500]})
except Exception as exc:
    log.append({"storage_error": repr(exc)[:200]})
(out / "cleanup.jsonl").write_text("\n".join(json.dumps(x) for x in log) + "\n")
print("\n".join(json.dumps(x) for x in log), flush=True)
