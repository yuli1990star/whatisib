"""Diagnostics for choosing the IB threshold: share of papers above candidate thresholds,
by journal, plus sample titles just above and just below each threshold in non-IB journals."""
import json, random
from collections import defaultdict
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
S = [json.loads(l) for l in open(D / "scores.jsonl")]
title = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l); title[w["work_id"]] = w["title"]
by = defaultdict(list)
for r in S: by[r["journal"]].append(r["ib"])
ths = [round(t, 3) for t in np.percentile(by["JIBS"], [5, 10, 20, 30])]
print("thresholds = JIBS 5th/10th/20th/30th percentile:", ths)
print("journal  " + "  ".join(f">{t}" for t in ths))
for j, v in sorted(by.items(), key=lambda kv: -np.median(kv[1])):
    v = np.array(v); print(f"{j:7s} " + "  ".join(f"{100*(v>=t).mean():5.0f}%" for t in ths))
random.seed(7)
for t in ths[1:3]:
    for side, lo, hi in (("just above", t, t + .01), ("just below", t - .01, t)):
        pool = [r for r in S if r["group"] in ("comparison", "strategy_anchor") and lo <= r["ib"] < hi]
        print(f"\n--- {side} {t} (SMJ and comparison journals), {len(pool)} papers in band")
        for r in random.sample(pool, min(8, len(pool))):
            print(f"  [{r['journal']} {r['year']}] {title[r['work_id']]}")
