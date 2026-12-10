"""Map layout and topics for IB papers only (IB-journal papers plus IB-by-vote papers elsewhere).

UMAP (cosine, n_neighbors 15, min_dist 0.1, seed 42) on the embeddings -> 2D
k-means (50, seed 42) on the embeddings -> topics
Ward clustering of the 50 topic centroids -> 10 regions
For labelling: the 5 papers closest to each topic centroid -> data/topics_for_labelling.json
Writes data/map_layout.jsonl (work_id, x, y, topic, region)
"""
import json
from pathlib import Path
import numpy as np
import umap
from sklearn.cluster import KMeans
from scipy.cluster.hierarchy import linkage, fcluster

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
N_TOPICS, N_REGIONS = 50, 10

ids = json.load(open(D / "emb_ids.json"))
E = np.load(D / "emb_all.npy")
info = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    info[w["work_id"]] = w
ex = set(json.load(open(D / "exclude_ids.json")))
vote = {}
for l in open(D / "scores.jsonl"):
    r = json.loads(l); vote[r["work_id"]] = r.get("ib_vote")
def is_ib(i):
    v = vote.get(i)
    return info[i]["group"] in ("ib_anchor", "ib_corpus") or (v is not None and v >= 0.5)
keep = np.array([i not in ex and is_ib(i) for i in ids])   # the map shows IB papers only
ids_m = [i for i, k in zip(ids, keep) if k]
X = E[keep]
print("papers on map:", len(ids_m))

xy = umap.UMAP(n_neighbors=15, min_dist=0.1, metric="cosine", random_state=42, low_memory=True,
               verbose=True).fit_transform(X)
km = KMeans(N_TOPICS, n_init=10, random_state=42).fit(X)
topic = km.labels_
cent = km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)
region = fcluster(linkage(cent, "ward"), N_REGIONS, "maxclust") - 1

with open(D / "map_layout.jsonl", "w") as f:
    for n, wid in enumerate(ids_m):
        f.write(json.dumps({"work_id": wid, "x": float(xy[n, 0]), "y": float(xy[n, 1]),
                            "topic": int(topic[n]), "region": int(region[topic[n]])}) + "\n")

out = []
for t in range(N_TOPICS):
    idx = np.where(topic == t)[0]
    sim = X[idx] @ cent[t]
    central = idx[np.argsort(-sim)[:10]]
    js = {}
    for i in idx:
        j = info[ids_m[i]]["journal"]; js[j] = js.get(j, 0) + 1
    out.append({"topic": t, "region": int(region[t]), "n": int(len(idx)),
                "journals": dict(sorted(js.items(), key=lambda kv: -kv[1])[:6]),
                "central": [{"title": info[ids_m[i]]["title"], "journal": info[ids_m[i]]["journal"],
                             "year": info[ids_m[i]]["year"]} for i in central]})
json.dump(out, open(D / "topics_for_labelling.json", "w"), indent=1, ensure_ascii=False)
print("MAP DONE")
