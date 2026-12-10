"""Fetch each scholar's ORCID works (DOIs and titles), so the ORCID record itself can say which papers
belong to the ORCID holder. An ORCID that OpenAlex attached but whose record lists none of the papers is not shown."""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
checks = {json.loads(l)["author_id"]: json.loads(l) for l in open(D / "author_checks.jsonl")}
orcids = sorted({r["orcid"] for r in checks.values() if r.get("orcid")})
out = D / "orcid_works.jsonl"
done = {json.loads(l)["orcid"] for l in open(out)} if out.exists() else set()
todo = [o for o in orcids if o not in done]
def get(o):
    req = urllib.request.Request(f"https://pub.orcid.org/v3.0/{o}/works", headers={"Accept": "application/json"})
    for t in range(3):
        try:
            js = json.load(urllib.request.urlopen(req, timeout=30)); break
        except Exception as e:
            js = None; time.sleep(2 * (t + 1))
    if js is None: return None
    dois, titles = set(), set()
    for g in js.get("group", []):
        for ws in g.get("work-summary", []):
            t = ((ws.get("title") or {}).get("title") or {}).get("value")
            if t: titles.add(t.lower().strip())
            for x in ((ws.get("external-ids") or {}).get("external-id") or []):
                if x.get("external-id-type") == "doi": dois.add(x["external-id-value"].lower())
    return {"orcid": o, "status": 200, "dois": sorted(dois), "titles": sorted(titles)}
print("to fetch", len(todo), flush=True)
with open(out, "a") as f, ThreadPoolExecutor(6) as ex:
    for i, r in enumerate(ex.map(get, todo)):
        if r: f.write(json.dumps(r) + "\n")
        if i % 500 == 0: print(i, flush=True); f.flush()
print("done")
