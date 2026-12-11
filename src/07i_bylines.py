"""Names as printed on the papers (OpenAlex raw_author_name for each authorship), so the directory can show each
scholar's name the way they sign their papers. Writes data/bylines.json: {work_id: [raw name per author position]}.
Only works not yet in the file are fetched."""
import json, time, urllib.request
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
F = D / "bylines.json"
out = json.load(open(F)) if F.exists() else {}
ids = [json.loads(l)["work_id"] for l in open(D / "corpus.jsonl")]
todo = [w for w in ids if w not in out]
print(f"{len(ids):,} works; fetching {len(todo):,}", flush=True)
for k in range(0, len(todo), 50):
    url = ("https://api.openalex.org/works?filter=openalex:" + "|".join(todo[k:k + 50]) +
           "&per-page=50&select=id,authorships&mailto=corrections@whatisib.org")
    for t in range(4):
        try: d = json.load(urllib.request.urlopen(url, timeout=60)); break
        except Exception as e: print(e, flush=True); time.sleep(4)
    else: continue
    for r in d["results"]:
        out[r["id"].split("/")[-1]] = [a.get("raw_author_name") or "" for a in r.get("authorships") or []]
    if k % 5000 == 0:
        json.dump(out, open(F, "w")); print(k, flush=True)
    time.sleep(.1)
json.dump(out, open(F, "w"))
print(f"done: {len(out):,}", flush=True)
