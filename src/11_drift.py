"""How close is IB research to each neighbouring field over time?
For each 5-year window, cosine similarity between the centroid of IB-journal papers and the
centroid of each anchor journal's papers from the same window (JIBS itself excluded from the IB side
when comparing to JIBS is not needed: we compare the IB journals as a group to SMJ, AER, JM, JF, JAP).
Also: share of IB papers (by the neighbour vote) that appear outside the IB journals, by window.
Writes data/drift.json
"""
import json
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1] / "data"
ids = json.load(open(D / "emb_ids.json")); E = np.load(D / "emb_all.npy")
ex = set(json.load(open(D / "exclude_ids.json")))
S = [json.loads(l) for l in open(D / "scores.jsonl")]
yr = np.array([r["year"] for r in S]); jr = np.array([r["journal"] for r in S]); g = np.array([r["group"] for r in S])
ok = np.array([i not in ex for i in ids])
ib = np.isin(g, ["ib_anchor", "ib_corpus"]) & ok
vote = np.array([r.get("ib_vote") if r.get("ib_vote") is not None else -1 for r in S])
wins = [(y, y + 4) for y in range(1980, 2025, 5)]
out = {"windows": [f"{a}-{b}" for a, b in wins], "similarity": {}, "n_ib": [], "outside_share": []}
def cen(m):
    c = E[m].mean(0); return c / np.linalg.norm(c)
out["similarity_jibs_only"] = {}
for key, side in (("similarity", ib), ("similarity_jibs_only", (jr == "JIBS") & ok)):
  for j in ["SMJ", "AER", "JM", "JF", "JAP", "AMJ"]:
    row = []
    for a, b in wins:
        w = (yr >= a) & (yr <= b)
        mi, mj = side & w, (jr == j) & ok & w
        row.append(round(float(cen(mi) @ cen(mj)), 4) if mi.sum() >= 30 and mj.sum() >= 30 else None)
    out[key][j] = row
for a, b in wins:
    w = (yr >= a) & (yr <= b) & ok
    n_in = int((ib & w).sum()); n_out = int((~ib & w & (vote >= 0.5)).sum())
    out["n_ib"].append(n_in + n_out)
    out["outside_share"].append(round(n_out / max(1, n_in + n_out), 3))
# overlap: put equal numbers of IB-journal papers and one journal's papers from the same window in a pool; for each IB paper,
# find its 10 most similar papers in the pool and count how many come from the other journal. If the two could not be told
# apart, half would; if they never overlapped, none would. Averaged over three random draws.
E32 = E.astype(np.float32); K = 10
out["overlap"] = {}
for j in ["SMJ", "AMJ", "JM", "AER", "JF", "JAP"]:
    row = []
    for a, b in wins:
        w = (yr >= a) & (yr <= b)
        A = np.where(ib & w)[0]; B = np.where((jr == j) & ok & w)[0]
        if len(A) < 30 or len(B) < 30: row.append(None); continue
        vals = []
        for seed in range(3):
            rng = np.random.default_rng(seed); n = min(len(A), len(B), 1500)
            P = np.concatenate([rng.choice(A, n, replace=False), rng.choice(B, n, replace=False)])
            lab = np.r_[np.zeros(n), np.ones(n)]
            sim = E32[P[:n]] @ E32[P].T
            sim[np.arange(n), np.arange(n)] = -9
            nn = np.argpartition(-sim, K, axis=1)[:, :K]
            vals.append(float(lab[nn].mean()))
        row.append(round(float(np.mean(vals)), 4))
    out["overlap"][j] = row
json.dump(out, open(D / "drift.json", "w"), indent=1)
print(json.dumps(out, indent=1))
