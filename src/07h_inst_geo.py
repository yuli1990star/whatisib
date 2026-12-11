"""Coordinates of every institution printed on a corpus paper, from the OpenAlex institutions API (data/inst_geo.json).
Only institutions not yet in the file are fetched. Used for the globe on the home page."""
import json, time, urllib.request
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
F = D / "inst_geo.json"
geo = json.load(open(F)) if F.exists() else {}
ids = set()
for l in open(D / "corpus.jsonl"):
    for a in json.loads(l)["authors"]:
        for i in a.get("institutions") or []:
            if i.get("inst_id"): ids.add(i["inst_id"])
todo = sorted(ids - set(geo))
print(f"{len(ids):,} institutions; fetching {len(todo):,}")
for k in range(0, len(todo), 50):
    url = ("https://api.openalex.org/institutions?filter=openalex:" + "|".join(todo[k:k + 50]) +
           "&per-page=50&select=id,geo&mailto=corrections@whatisib.org")
    for t in range(3):
        try: d = json.load(urllib.request.urlopen(url, timeout=60)); break
        except Exception as e: print(e); time.sleep(3)
    else: continue
    for r in d["results"]:
        g = r.get("geo") or {}
        if g.get("latitude") is not None: geo[r["id"].split("/")[-1]] = [round(g["latitude"], 3), round(g["longitude"], 3), g.get("city")]
    time.sleep(.12)
json.dump(geo, open(F, "w"))
print(f"{len(geo):,} with coordinates")
