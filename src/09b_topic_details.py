"""Per-topic details for the Themes page: central papers, counts by 5-year window, leading scholars,
and papers whose main topic is elsewhere but which are almost as close to this topic
(secondary topic: second-nearest topic centroid within SECOND_GAP cosine of the nearest).
Writes data/topic_details.json."""
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1] / "data"
ids = json.load(open(D / "emb_ids.json")); E = np.load(D / "emb_all.npy")
row = {w: k for k, w in enumerate(ids)}
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from ibdef import is_ib
SC = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
_C = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "corpus.jsonl")}
# the layout was computed on neighbour-vote IB papers; papers that fail the IB-term rule are dropped here
L = [r for r in (json.loads(l) for l in open(D / "map_layout.jsonl")) if is_ib(_C[r["work_id"]], SC.get(r["work_id"]))]
merge = json.load(open(D / "author_merge.json"))
W = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l); W[w["work_id"]] = w
wins = list(range(1970, 2030, 5))
SECOND_GAP = 0.01
X_all = E[[row[r["work_id"]] for r in L]]
t_all = np.array([r["topic"] for r in L])
C = np.stack([X_all[t_all == k].mean(0) for k in range(t_all.max() + 1)])
C /= np.linalg.norm(C, axis=1, keepdims=True)
SIM = X_all @ C.T
also = defaultdict(list)
for n, r in enumerate(L):
    o = np.argsort(-SIM[n])
    second = int(o[1]) if o[0] == r["topic"] else int(o[0])
    if SIM[n, r["topic"]] - SIM[n, second] < SECOND_GAP:
        also[second].append((float(SIM[n, second]), r["work_id"]))
by_t = defaultdict(list)
for r in L:
    by_t[r["topic"]].append(r["work_id"])
out = {}
for t, wids in sorted(by_t.items()):
    X = E[[row[w] for w in wids]]
    c = X.mean(0); c /= np.linalg.norm(c)
    order = np.argsort(-(X @ c))
    counts = Counter((W[w]["year"] - 1970) // 5 for w in wids)
    auth = Counter()
    for w in wids:
        for a in {merge.get(a["author_id"], a["author_id"]) for a in W[w]["authors"] if a.get("author_id")}:
            auth[a] += 1
    out[t] = {"region": next(r["region"] for r in L if r["topic"] == t), "n": len(wids),
              "central": [wids[i] for i in order[:10]],
              "by_window": [counts.get(k, 0) for k in range(len(wins))],
              "top_authors": auth.most_common(8),
              "also_n": len(also[t]), "also": [w for _, w in sorted(also[t], reverse=True)[:10]]}
json.dump({"windows": wins, "topics": out}, open(D / "topic_details.json", "w"))
print("TOPIC DETAILS DONE", len(out))
