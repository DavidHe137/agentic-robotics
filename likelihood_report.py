"""Tables from the answers of likelihood.py. Run: uv run likelihood_report.py out.jsonl"""
import json
import sys
from collections import defaultdict

import numpy as np

NEAR = 2


def log_mean(values):
    return float(np.logaddexp.reduce(values) - np.log(len(values)))


def interval(values):
    draws = np.random.default_rng(0).choice(values, (2000, len(values)))
    return "{:.1f} [{:.1f}, {:.1f}]".format(np.mean(values), *np.percentile(draws.mean(1), [2.5, 97.5]))


cells = defaultdict(lambda: defaultdict(list))
for line in open(sys.argv[1]):
    row = json.loads(line)
    cells[row["facts"], row["thinks"], row["format"]][row["seed"]].append(row)

print("| Facts | Reasoning | Format | xy log density, one thought | xy log density, mean over thoughts | Right place beats 4 wrong places | Within 2 cm | Median error | Rest, demo | Rest, direct grasp | No answer |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for (facts, thinks, style), seeds in sorted(cells.items()):
    single, marginal, wins, near, errors, rest, direct, missing = [], [], [], [], [], [], [], 0
    for rows in seeds.values():
        missing += sum("error" in r for r in rows)
        rows = [r for r in rows if "error" not in r]
        if not rows:
            continue
        # scores: [thought, place, (x and y, rest)]
        scores = np.array([r["scores"] for r in rows])
        shift = np.log(rows[0]["cells"])
        places = [log_mean(scores[:, p, 0]) for p in range(scores.shape[1])]
        single.append(scores[:, 0, 0].mean() + shift)
        marginal.append(places[0] + shift)
        wins.append(places[0] > max(places[1:]))
        distance = [np.hypot(*np.subtract(p, r["truth"])) if p else np.inf for r in rows for p in r["points"]]
        near.append(100 * np.mean(np.array(distance) < NEAR))
        errors += distance
        rest.append(log_mean(scores[:, 0, 1]))
        direct.append(log_mean([r["direct"][1] for r in rows]))
    print(
        f"| {facts} | {thinks} | {style} | {interval(single)} | {interval(marginal)} | {sum(wins)}/{len(wins)} | {interval(near)} "
        f"| {np.median(errors):.1f} | {np.mean(rest):.1f} | {np.mean(direct):.1f} | {missing} |"
    )
