"""Fetch the name each ORCID holder gives in their own record (given and family names), used to show a scholar's
name in the order they use themselves, since OpenAlex sometimes reverses Chinese and Korean names."""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
orcids = sorted({json.loads(l)["orcid"] for l in open(D / "orcid_works.jsonl")})
out = D / "orcid_names.jsonl"
done = {json.loads(l)["orcid"] for l in open(out)} if out.exists() else set()
def get(o):
    req = urllib.request.Request(f"https://pub.orcid.org/v3.0/{o}/personal-details", headers={"Accept": "application/json"})
    for t in range(3):
        try:
            js = json.load(urllib.request.urlopen(req, timeout=30)); break
        except Exception:
            js = None; time.sleep(2 * (t + 1))
    if js is None: return None
    n = js.get("name") or {}
    g = ((n.get("given-names") or {}).get("value")) or ""
    f = ((n.get("family-name") or {}).get("value")) or ""
    return {"orcid": o, "given": g, "family": f}
todo = [o for o in orcids if o not in done]
print("to fetch", len(todo), flush=True)
with open(out, "a") as fo, ThreadPoolExecutor(6) as ex:
    for i, r in enumerate(ex.map(get, todo)):
        if r: fo.write(json.dumps(r, ensure_ascii=False) + "\n")
        if i % 1000 == 0: print(i, flush=True); fo.flush()
print("done")
