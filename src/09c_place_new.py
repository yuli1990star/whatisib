"""Place IB papers added after the map was drawn, without redrawing it (so topics and their labels stay put).
Topic: the topic whose centroid (mean vector of its mapped papers) is closest. Position: the mean map position of
the 10 most similar mapped papers. Papers that no longer count as IB are simply not shown by the site builder."""
import json, sys
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; D = ROOT / "data"
sys.path.insert(0, str(ROOT / "src")); from ibdef import is_ib
ids = json.load(open(D / "emb_ids.json")); E = np.load(D / "emb_all.npy").astype(np.float32); row = {w: k for k, w in enumerate(ids)}
L = [json.loads(l) for l in open(D / "map_layout.jsonl")]
have = {r["work_id"] for r in L}
S = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
ex = set(json.load(open(D / "exclude_ids.json")))
C = [json.loads(l) for l in open(D / "corpus.jsonl")]
new = [w["work_id"] for w in C
       if w["work_id"] not in ex and w["work_id"] not in have and w["work_id"] in row and is_ib(w, S.get(w["work_id"]))]

M = [r for r in L if r["work_id"] in row]
ME = E[[row[r["work_id"]] for r in M]]
xy = np.array([[r["x"], r["y"]] for r in M]); tp = np.array([r["topic"] for r in M])
reg = {r["topic"]: r["region"] for r in L}
cent = np.stack([ME[tp == t].mean(0) for t in range(tp.max() + 1)]); cent /= np.linalg.norm(cent, axis=1, keepdims=True)
with open(D / "map_layout.jsonl", "a") as f:
    for w in new:
        v = E[row[w]]; t = int(np.argmax(cent @ v)); nn = np.argsort(-(ME @ v))[:10]
        x, y = xy[nn].mean(0)
        f.write(json.dumps({"work_id": w, "x": float(x), "y": float(y), "topic": t, "region": reg[t], "placed": True}) + "\n")
print("placed", len(new), "new papers on the existing map")
