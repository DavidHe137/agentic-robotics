import json
import sys
from collections import defaultdict

import numpy as np

rows = defaultdict(dict)
for f in sys.argv[1:]:
    for line in open(f):
        r = json.loads(line)
        p = [q[:3] for q in r["preds"] if q]
        if p:
            rows[r["turn"], r["arm"]][r["seed"]] = (np.mean(p, 0), [r["expert"][k] for k in ("dx", "dy", "dz")], r["logprob"], np.median(np.linalg.norm(np.array(p)[:, :2] - [r["expert"]["dx"], r["expert"]["dy"]], axis=1)),
                                                   np.mean([q[3] == r["expert"]["gripper"] for q in r["preds"] if q]), r["gen_tokens"])
for turn in (1, 2):
    control = rows[turn, "control"]
    print(f"\nturn {turn}\n{'arm':22}{'n':>4}{'xy err cm':>11}{'shift dx':>16}{'shift dy':>16}{'dlogprob':>10}{'grip ok':>9}{'tok':>7}")
    for (t, arm), v in rows.items():
        if t != turn:
            continue
        k = [s for s in v if s in control]
        d = np.array([v[s][0] - control[s][0] for s in k])
        se = d.std(0) / len(k) ** 0.5
        print(f"{arm:22}{len(k):4}{np.median([v[s][3] for s in k]):11.1f}{d[:, 0].mean():+9.1f} ±{se[0]:4.1f}{d[:, 1].mean():+10.1f} ±{se[1]:4.1f}"
              f"{np.mean([v[s][2] - control[s][2] for s in k]):+10.1f}{np.mean([v[s][4] for s in k]):9.0%}{np.mean([v[s][5] for s in k]):7.0f}")
