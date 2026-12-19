import sys, time
import run
a, b = map(int, run.C["sft_seeds"].split(":"))
t = time.time()
for s in range(a, b, 25):
    res = run.run(None, list(range(s, min(s + 25, b))), "demos", expert=True, write=False)
    print("seeds", s, "ok", sum(st["success"] for st, _, _ in res), "t", round(time.time() - t), flush=True)
