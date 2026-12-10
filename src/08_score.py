"""Anchor scores for every embedded paper.

For each anchor set (JIBS, SMJ, AER, JM, JF, JAP) a paper's score is the mean cosine
similarity to its k=10 nearest papers in that set (a paper never counts itself).
Writes data/scores.jsonl: work_id, journal, group, year, ib, smj, aer, jm, jf, jap
and data/emb_all.npy (float32, row order = data/emb_ids.json) for later steps.
"""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
K = 10
ANCHORS = {"ib": "JIBS", "smj": "SMJ", "aer": "AER", "jm": "JM", "jf": "JF", "jap": "JAP"}

ids = json.load(open(D / "emb_ids.json"))
shards = sorted((D / "emb_shards").glob("*.npy"))
E = np.concatenate([np.load(s).astype(np.float32) for s in shards])
import os
if os.environ.get("PARTIAL"):
    ids = ids[:len(E)]
assert len(E) == len(ids), (len(E), len(ids))
E /= np.linalg.norm(E, axis=1, keepdims=True)
np.save(D / "emb_all.npy", E)

meta = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    meta[w["work_id"]] = (w["journal"], w["group"], w["year"])
jr = np.array([meta[i][0] for i in ids])

scores = {}
for key, j in ANCHORS.items():
    A_idx = np.where(jr == j)[0]
    if len(A_idx) < K:
        print("skip", key, "(no anchor papers in this partial run)"); continue
    A = E[A_idx]
    out = np.empty(len(E), dtype=np.float32)
    for s in range(0, len(E), 4096):
        sim = E[s:s + 4096] @ A.T                       # (b, |A|)
        # remove self-similarity for anchor papers
        rows = np.arange(s, min(s + 4096, len(E)))
        self_pos = np.searchsorted(A_idx, rows)
        hit = (self_pos < len(A_idx)) & (A_idx[np.minimum(self_pos, len(A_idx) - 1)] == rows)
        sim[np.where(hit)[0], self_pos[hit]] = -1
        top = np.partition(sim, -K, axis=1)[:, -K:]
        out[s:s + 4096] = top.mean(1)
    scores[key] = out
    print(key, j, len(A_idx), "anchor papers; median score in own journal",
          round(float(np.median(out[A_idx])), 3), "overall", round(float(np.median(out)), 3))

with open(D / "scores.jsonl", "w") as f:
    for n, wid in enumerate(ids):
        j, g, y = meta[wid]
        f.write(json.dumps({"work_id": wid, "journal": j, "group": g, "year": y,
                            **{k: round(float(v[n]), 4) for k, v in scores.items()}}) + "\n")
print("SCORES DONE")
