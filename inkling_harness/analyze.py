"""Per-variant table from runs/<run>/results.jsonl (or several runs).

    python analyze.py runs/s1 [runs/s2 ...] [--by-suite]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path


def load(paths):
    rows = []
    for p in paths:
        f = Path(p) / "results.jsonl" if Path(p).is_dir() else Path(p)
        for line in open(f):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def table(rows, key=lambda r: r.get("variant")):
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    out = ["| variant | success | rounds | gen tok / ep | think % | tok / success | cache hit % | s / call | min / ep | api err | parse err | ends |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted(groups, key=lambda x: str(x)):
        g = groups[k]
        n = len(g)
        ok = sum(1 for r in g if r.get("success"))
        rounds = sum(r.get("rounds", 0) for r in g)
        gen = sum(r.get("gen_tokens", 0) for r in g)
        think = sum(r.get("think_tokens", 0) for r in g)
        pt = sum(r.get("prompt_tokens", 0) for r in g)
        ch = sum(r.get("cache_hit", 0) for r in g)
        ss = sum(r.get("sample_s", 0) for r in g)
        wall = sum(r.get("wall_s", 0) for r in g)
        ends = defaultdict(int)
        for r in g:
            e = str(r.get("end_reason", "?")).split(":")[0]
            ends[e] += 1
        out.append(
            f"| {k} | {ok}/{n} ({100 * ok / n:.0f}%) | {rounds / n:.1f} | {gen / n / 1000:.1f}k | "
            f"{100 * think / max(gen, 1):.0f} | {(gen / ok / 1000):.1f}k | " if ok else
            f"| {k} | {ok}/{n} (0%) | {rounds / n:.1f} | {gen / n / 1000:.1f}k | {100 * think / max(gen, 1):.0f} | - | "
        )
        out[-1] += (f"{100 * ch / max(pt, 1):.0f} | {ss / max(rounds, 1):.1f} | {wall / n / 60:.1f} | "
                    f"{sum(r.get('api_errors', 0) for r in g)} | {sum(r.get('parse_errors', 0) for r in g)} | "
                    + ", ".join(f"{e} {c}" for e, c in sorted(ends.items())) + " |")
    return "\n".join(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rows = load(args)
    print(table(rows))
    if "--by-suite" in sys.argv:
        print()
        print(table(rows, key=lambda r: (r.get("variant"), (r.get("env") or {}).get("suite"))))
    if "--by-task" in sys.argv:
        print()
        print(table(rows, key=lambda r: ((r.get("env") or {}).get("suite"), (r.get("env") or {}).get("task_id"))))
