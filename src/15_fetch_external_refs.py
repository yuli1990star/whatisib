"""Works outside our map (books, chapters, papers in other journals, non-IB papers in our journals) that IB papers
cite at least 20 times. They join the citation network as reference nodes; we keep only bibliographic metadata."""
import json, time, urllib.request, urllib.parse
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
MIN = 20
L = {json.loads(l)["work_id"] for l in open(D / "map_layout.jsonl")}
c = Counter()
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in L:
        for r in set(w["referenced_works"] or []):
            if r not in L: c[r] += 1
ids = [k for k, v in c.items() if v >= MIN]
out = D / "external_refs.jsonl"
have = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
todo = [i for i in ids if i not in have]
print("external works cited >=", MIN, "times:", len(ids), "to fetch:", len(todo))
with open(out, "a") as f:
    for s in range(0, len(todo), 50):
        b = todo[s:s + 50]
        q = urllib.parse.urlencode({"filter": "openalex_id:" + "|".join(b), "per-page": 50,
                                    "select": "id,display_name,publication_year,type,doi,primary_location,authorships"})
        for t in range(3):
            try:
                js = json.load(urllib.request.urlopen("https://api.openalex.org/works?" + q, timeout=60)); break
            except Exception as e:
                js = None; time.sleep(3)
        for r in (js or {}).get("results", []):
            src = ((r.get("primary_location") or {}).get("source") or {})
            au = [a["author"]["display_name"] for a in (r.get("authorships") or [])[:3]]
            f.write(json.dumps({"id": r["id"].rsplit("/", 1)[-1], "title": r.get("display_name"), "year": r.get("publication_year"),
                                "type": r.get("type"), "doi": r.get("doi"), "venue": src.get("display_name"), "authors": au,
                                "n_authors": len(r.get("authorships") or []), "cited_by_ib": c[r["id"].rsplit("/", 1)[-1]]}, ensure_ascii=False) + "\n")
        time.sleep(0.2)
print("done")
