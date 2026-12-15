import collections
import json
import math
import sys

ORDER = ["L0_control", "L1_bare_prompt", "L4_av512", "L3_no_wrist", "L2_no_proprio", "L7_window3", "L8_chunk",
         "L9_no_feedback", "L5_eff01", "L10_bare", "X1_abs", "X2_point_nodepth"]


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


rows, seen = [], set()
for r in (json.loads(l) for f in sys.argv[1:] for l in open(f) if l.strip()):
    e = r["env"]
    key = (r["variant"], e["suite"], e["task_id"], e["trial_id"], r.get("sample", 0))
    if key not in seen and not r["end_reason"].startswith(("crash", "api")):
        seen.add(key)
        rows.append(r)
by = collections.defaultdict(list)
for r in rows:
    by[r["variant"]].append(r)
print("| arm | success | 95% CI | gen tok / ep | gen tok / success | rounds | mixed groups | groups with any success | ends: budget / context / max_rounds / parse / other |")
print("|---|---|---|---|---|---|---|---|---|")
for v in ORDER + sorted(set(by) - set(ORDER)):
    rs = by.get(v)
    if not rs:
        continue
    n, k = len(rs), sum(r["success"] for r in rs)
    lo, hi = wilson(k, n)
    tok = sum(r.get("gen_tokens", 0) for r in rs)
    groups = collections.defaultdict(list)
    for r in rs:
        e = r["env"]
        groups[(e["suite"], e["task_id"], e["trial_id"])].append(r["success"])
    mixed = sum(1 for g in groups.values() if 0 < sum(g) < len(g))
    anys = sum(1 for g in groups.values() if sum(g) > 0)
    ends = collections.Counter(r["end_reason"].split(":")[0] for r in rs)
    other = n - sum(ends[x] for x in ("success", "budget", "context", "max_rounds", "parse"))
    per_succ = f"{tok / k / 1000:.0f}k" if k else "-"
    print(f"| {v} | {k}/{n} ({100 * k / n:.0f}%) | {100 * lo:.0f}-{100 * hi:.0f}% | {tok / n / 1000:.1f}k | {per_succ} | "
          f"{sum(r.get('rounds', 0) for r in rs) / n:.1f} | {mixed}/{len(groups)} | {anys}/{len(groups)} | "
          f"{ends['budget']} / {ends['context']} / {ends['max_rounds']} / {ends['parse']} / {other} |")
print()
print("Per-task successes (group of samples from one initial state):")
for v in ORDER + sorted(set(by) - set(ORDER)):
    rs = by.get(v)
    if not rs:
        continue
    groups = collections.defaultdict(list)
    for r in rs:
        e = r["env"]
        groups[(e["suite"].replace("libero_", ""), e["task_id"], e["trial_id"])].append(int(r["success"]))
    print(f"- {v}: " + ", ".join(f"{s}{t}: {sum(g)}/{len(g)}" for (s, t, _), g in sorted(groups.items())))
