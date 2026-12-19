import sys, os, json, tinker
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rc = tinker.RestClient()
for a in sys.argv[2:]:
    if a.startswith("delete="):
        for p in a[7:].split(","):
            rc.delete_checkpoint_from_tinker_path(p).result()
            print("deleted", p, flush=True)
rows = []
while True:
    cps = rc.list_user_checkpoints(limit=100, offset=len(rows)).result().checkpoints
    rows += [c.model_dump(mode="json") for c in cps]
    if len(cps) < 100:
        break
print("checkpoints", len(rows), "bytes", sum(r.get("size_bytes") or 0 for r in rows), flush=True)
with open(f"{out}/ckpts.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
        print(r, flush=True)
