import json
import re
import sys
from collections import defaultdict

import numpy as np

rng = np.random.default_rng(0)


def reparse(r):
    if r["pred"] is None:
        for m in reversed(re.findall(r"\{[^{}]*\}", r["answer"])):
            try:
                r["pred"] = json.loads(re.sub(r"\+?(-?[\d.]+) *cm", r"\1", m))
                break
            except ValueError:
                continue
    return r


def vec(pred, keys):
    try:
        return [float(str(pred[k]).replace("cm", "")) for k in keys]
    except (TypeError, KeyError, ValueError):
        return None


def ci(x):
    x = np.asarray(x, float)
    b = np.sort([x[rng.integers(len(x), size=len(x))].mean() for _ in range(1000)])
    return f"{x.mean():.0%} [{b[25]:.0%}, {b[975]:.0%}]"


def pixels(rows):
    p = [vec(r["pred"], "uv") for r in rows]
    ok = [(a, r) for a, r in zip(p, rows) if a]
    P, T = np.array([a for a, _ in ok]), np.array([r["truth"] for _, r in ok])
    e = np.linalg.norm(P - T, axis=1)
    s = f"median err {np.median(e):.0f}/1000, bias {np.median(P - T, axis=0).round()}, mean-guess err {np.median(np.linalg.norm(T - T.mean(0), axis=1)):.0f}"
    if "before" in rows[0]["meta"]:
        B = np.array([r["meta"]["before"] for _, r in ok])
        s += f", no-move err {np.median(np.linalg.norm(B - T, axis=1)):.0f}, cos {np.median([np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b) for a, b in zip(P - B, T - B) if np.linalg.norm(a) > 0]):.2f}"
    if "box" in rows[0]["meta"]:
        hit = [bool(a) and b[0] <= a[0] <= b[2] and b[1] <= a[1] <= b[3] for a, b in ((x, r["meta"]["box"]) for x, r in zip(p, rows))]
        s = f"in box {ci(hit)}, " + s
    return s


def metric(rows, keys):
    ok = [(vec(r["pred"], keys), r["truth"]) for r in rows]
    ok = [(a, t) for a, t in ok if a]
    if len(ok) < 3:
        return f"n={len(ok)}"
    P, T = map(np.array, zip(*ok))
    E = P - T
    out = [f"n={len(ok)} median|err| " + "/".join(f"{v:.1f}" for v in np.median(np.abs(E), axis=0)) + " cm (mean-guess " +
           "/".join(f"{v:.1f}" for v in np.median(np.abs(T - np.median(T, axis=0)), axis=0)) + ")",
           "bias " + "/".join(f"{v:+.1f}" for v in np.median(E, axis=0)),
           "r " + "/".join(f"{np.corrcoef(P[:, i], T[:, i])[0, 1]:.2f}" for i in range(3)),
           "slope " + "/".join(f"{np.polyfit(T[:, i], P[:, i], 1)[0]:.2f}" for i in range(3)),
           f"xy within 2 cm {ci(np.linalg.norm(E[:, :2], axis=1) < 2)}"]
    return ", ".join(out)


def choice(rows, key="answer"):
    get = lambda r: str((r["pred"] or {}).get(key, "")).strip().lower() if isinstance(r["pred"], dict) else ""
    hit = [get(r) == str(r["truth"]).lower() for r in rows]
    by = defaultdict(list)
    for r, h in zip(rows, hit):
        by[r["meta"].get("phase") or r["truth"]].append(h)
    extra = ""
    if rows[0]["probe"].startswith("judge"):
        said, true = np.array([get(r) == "no" for r in rows]), np.array([r["truth"] == "no" for r in rows])
        extra = f", failure precision {(said & true).sum()}/{said.sum()}, failure recall {(said & true).sum()}/{true.sum()}, recall by cause " + ", ".join(
            f"{c} {sum(a for a, r in zip(said, rows) if r['meta']['cause'] == c)}/{sum(r['meta']['cause'] == c for r in rows)}" for c in ("missed", "dropped", "not_lifted"))
    if "opts" in rows[0]["meta"]:
        table = defaultdict(int)
        for r in rows:
            i = "abcde".find(get(r) or "?")
            table[r["meta"]["phase"], r["meta"]["opts"][i] if 0 <= i < len(r["meta"]["opts"]) else "none"] += 1
        extra += "\n    truth->said " + ", ".join(f"{a}->{b} {n}" for (a, b), n in sorted(table.items()))
    return f"correct {ci(hit)}{extra}, by truth " + ", ".join(f"{k} {sum(v)}/{len(v)}" for k, v in sorted(by.items()))


def side(rows):
    s = []
    for i, k in ((1, "y"), (0, "x")):
        for lo, hi in ((2, 6), (6, 99)):
            h = [str((r["pred"] or {}).get(k, "")).lower() == r["truth"][k] for r in rows if lo <= abs(r["meta"]["rel"][i]) < hi]
            s.append(f"{k} {lo}-{hi} cm: {ci(h)} (n={len(h)})")
    return ", ".join(s)


def score(rows):
    t = rows[0]["truth"]
    if isinstance(t, dict):
        return side(rows)
    if isinstance(t, str):
        return choice(rows)
    if len(t) == 2:
        return pixels(rows)
    return metric(rows, "xyz" if '{"x": cm' in rows[0]["text"] else ("dx", "dy", "dz"))


if __name__ == "__main__":
    groups = defaultdict(list)
    for f in sys.argv[1:]:
        for line in open(f):
            r = reparse(json.loads(line))
            groups[r["probe"], r["size"], r.get("effort", 0.5)].append(r)
    for (p, size, eff), rows in sorted(groups.items()):
        print(f"{p} @{size} e{eff} n={len(rows)} unparsed={sum(r['pred'] is None for r in rows)} tok={np.mean([r['gen_tokens'] for r in rows]):.0f}\n    {score(rows)}")
