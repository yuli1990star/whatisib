"""Nearest-neighbour IB vote.
For every embedded paper, take its 20 most similar papers from OTHER journals (so a journal's
house style cannot vote for itself) and record the share that are IB-journal papers.
A paper outside the IB journals counts as an IB paper when this share is >= 0.5.
Adds "ib_vote" to data/scores.jsonl. Excluded items (04b) are neither scored nor used as neighbours.
"""
import json
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1] / "data"
K = 20
ids = json.load(open(D / "emb_ids.json"))
E = np.load(D / "emb_all.npy")
ex = set(json.load(open(D / "exclude_ids.json")))
S = [json.loads(l) for l in open(D / "scores.jsonl")]
assert [r["work_id"] for r in S] == ids
jr = np.array([r["journal"] for r in S])
isib = np.isin(np.array([r["group"] for r in S]), ["ib_anchor", "ib_corpus"])
dead = np.array([i in ex for i in ids])
vote = np.full(len(ids), np.nan, dtype=np.float32)
for s in range(0, len(ids), 2048):
    sim = E[s:s + 2048] @ E.T
    sim[jr[s:s + 2048, None] == jr[None, :]] = -1
    sim[:, dead] = -1
    nn = np.argpartition(-sim, K, axis=1)[:, :K]
    vote[s:s + 2048] = isib[nn].mean(1)
with open(D / "scores.jsonl", "w") as f:
    for r, v, d in zip(S, vote, dead):
        r["ib_vote"] = None if d else round(float(v), 3)
        f.write(json.dumps(r) + "\n")
print("VOTE DONE")
