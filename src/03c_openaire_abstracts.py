"""Abstracts for papers that still have none, from the OpenAIRE Graph (open metadata, api.openaire.eu, v3).
Only papers in the IB journals (any year) and in the other journals from 1990 on are looked up; earlier papers in
economics and finance journals were mostly published without an abstract. Results go to data/openaire_abstracts.json
({work_id: abstract}); 04_build_corpus.py (or the patch below) merges them. Nothing here is published."""
import json, time, re, html, urllib.request, urllib.parse
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
F = D / "openaire_abstracts.json"
out = json.load(open(F)) if F.exists() else {}
tried = set(out.get("_tried", []))
IBJ = {"JIBS", "JWB", "IBR", "MIR", "JIM", "GSJ", "JIBP"}
todo = []
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w.get("abstract") or not w.get("doi") or w["work_id"] in tried: continue
    if w["journal"] in IBJ or w["year"] >= 1990: todo.append((w["work_id"], w["doi"].replace("https://doi.org/", ""), w["title"]))
print(len(todo), "to look up", flush=True)
clean = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
for k, (wid, doi, title) in enumerate(todo):
    url = "https://api.openaire.eu/graph/v3/research-products?pageSize=5&pid=" + urllib.parse.quote(doi)
    for t in range(3):
        try: d = json.load(urllib.request.urlopen(url, timeout=40)); break
        except Exception as e:
            if "429" in str(e): time.sleep(60)
            else: time.sleep(3)
    else: continue
    tried.add(wid)
    for r in d.get("results") or []:
        if norm(r.get("mainTitle"))[:40] != norm(title)[:40]: continue
        ds = sorted((clean(x) for x in r.get("descriptions") or []), key=len, reverse=True)
        if ds and len(ds[0]) >= 250 and not ds[0].lower().startswith(("abstract not available", "no abstract")):
            out[wid] = ds[0]; break
    if k % 100 == 0:
        out["_tried"] = sorted(tried); json.dump(out, open(F, "w")); print(k, len(out) - 1, flush=True)
    time.sleep(.25)
out["_tried"] = sorted(tried); json.dump(out, open(F, "w"))
print("done:", len(out) - 1, "abstracts found", flush=True)
