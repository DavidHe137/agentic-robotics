"""Open Tinker sessions one at a time from one process until the server refuses or LIMIT is reached.

Each session = its own ServiceClient + sampling client for the free Inkling model, kept alive,
with one tiny sample to confirm it's real. Then every session is closed.
"""
import json, os, sys, time, traceback
import tinker

MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
LIMIT = int(os.environ.get("LIMIT", "300"))
TOKS = [785, 6722, 374]  # a few arbitrary token ids; output is irrelevant

sessions, log = [], []
first_error = None
t0 = time.time()
params = tinker.SamplingParams(max_tokens=2, temperature=1.0)
for i in range(1, LIMIT + 1):
    step = {"n": i}
    try:
        svc = tinker.ServiceClient()
        sessions.append(svc)
        cli = svc.create_sampling_client(base_model=MODEL)
        if hasattr(cli, "result"):
            cli = cli.result()
        step["created_s"] = round(time.time() - t0, 1)
        r = cli.sample(tinker.ModelInput.from_ints(TOKS), 1, params).result()
        step["sample_ok"] = bool(r.sequences)
    except Exception as exc:
        step["error_type"] = type(exc).__name__
        step["error"] = str(exc)[:2000]
        step["status"] = getattr(exc, "status_code", None)
        first_error = step
        print(json.dumps(step), flush=True)
        traceback.print_exc()
        log.append(step)
        break
    log.append(step)
    if i % 10 == 0 or i >= 245:
        print(json.dumps(step), flush=True)

print("SUMMARY", json.dumps({"opened_ok": len([s for s in log if s.get("sample_ok")]),
                            "first_error": first_error, "elapsed_s": round(time.time() - t0, 1)}), flush=True)
closed = 0
for s in sessions:
    try:
        r = s.close("success"); r.result() if hasattr(r, "result") else None; closed += 1
    except Exception as exc:
        print("close failed:", type(exc).__name__, str(exc)[:200])
print(f"closed {closed}/{len(sessions)} service clients", flush=True)
json.dump(log, open("session_cap_log.json", "w"))
