"""OpenAlex author records for directory candidates: affiliations with years across ALL of an
author's works (not only our 21 journals), and last known institutions.
Writes data/oa_authors.jsonl (resumable). OPENALEX_API_KEY is used if set."""
import json, os, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = D / "oa_authors.jsonl"
KEY = os.environ.get("OPENALEX_API_KEY", "")

ids = {l.split('"author_id": "')[1].split('"')[0] for l in open(D / "author_checks.jsonl")}
for k, v in json.load(open(D / "author_merge.json")).items():
    ids.add(k); ids.add(v)
done = {json.loads(l)["id"] for l in open(OUT)} if OUT.exists() else set()
todo = sorted(ids - done)
print(f"authors {len(ids):,}; cached {len(done):,}; to fetch {len(todo):,}")
s = requests.Session()
for i in range(0, len(todo), 50):
    batch = todo[i:i + 50]
    p = {"filter": "id:" + "|".join(batch), "per-page": 50,
         "select": "id,display_name,orcid,affiliations,last_known_institutions"}
    if KEY: p["api_key"] = KEY
    for attempt in range(5):
        r = s.get("https://api.openalex.org/authors", params=p, timeout=60)
        if r.status_code == 200: break
        time.sleep(2 ** attempt)
    r.raise_for_status()
    with open(OUT, "a") as f:
        got = set()
        for a in r.json()["results"]:
            aid = a["id"].rsplit("/", 1)[-1]; got.add(aid)
            f.write(json.dumps({"id": aid, "name": a["display_name"], "orcid": a.get("orcid"),
                                "affiliations": [{"name": x["institution"]["display_name"], "type": x["institution"].get("type"),
                                                  "country": x["institution"].get("country_code"), "years": x.get("years", [])}
                                                 for x in a.get("affiliations") or []],
                                "last_known": [x["display_name"] for x in a.get("last_known_institutions") or []]},
                               ensure_ascii=False) + "\n")
        for miss in set(batch) - got:      # merged or deleted in OpenAlex
            f.write(json.dumps({"id": miss, "missing": True}) + "\n")
    if i % 1000 == 0:
        print(f"{i:,}", flush=True)
print("OA AUTHORS DONE")
