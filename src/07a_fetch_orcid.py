"""Fetch public ORCID employment records for directory candidates.

Candidates: authors in data/authors.jsonl with an ORCID and either >=1 IB-journal
paper, or listed in data/extra_orcid_candidates.txt (added after IB scoring).
Cache: data/orcid_cache.jsonl (resumable; one line per ORCID).
Public API, no key: https://pub.orcid.org/v3.0/{id}/employments
"""
import json, time, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "orcid_cache.jsonl"
EXTRA = ROOT / "data" / "extra_orcid_candidates.txt"

def bare(o):
    return o.rsplit("/", 1)[-1] if o else None

ids = set()
for line in open(ROOT / "data" / "authors.jsonl"):
    a = json.loads(line)
    if a["orcid"] and a["n_ib_journal_papers"] > 0:
        ids.add(bare(a["orcid"]))
if EXTRA.exists():
    ids |= {l.strip() for l in open(EXTRA) if l.strip()}

done = set()
if CACHE.exists():
    done = {json.loads(l)["orcid"] for l in open(CACHE)}
todo = sorted(ids - done)
print(f"candidates {len(ids):,}; cached {len(done):,}; to fetch {len(todo):,}")

lock = threading.Lock()
sess = requests.Session()
sess.headers.update({"Accept": "application/json", "User-Agent": "whatisib.org research crawler"})

def parse(js):
    out = []
    for g in js.get("affiliation-group") or []:
        for s in g.get("summaries") or []:
            e = s.get("employment-summary") or {}
            org = e.get("organization") or {}
            def yr(d):
                return int(d["year"]["value"]) if d and d.get("year") else None
            out.append({
                "org": org.get("name"),
                "country": (org.get("address") or {}).get("country"),
                "dept": e.get("department-name"),
                "role": e.get("role-title"),
                "start": yr(e.get("start-date")),
                "end": yr(e.get("end-date")),
            })
    return out

def fetch(oid):
    for attempt in range(4):
        try:
            r = sess.get(f"https://pub.orcid.org/v3.0/{oid}/employments", timeout=20)
            if r.status_code == 200:
                rec = {"orcid": oid, "status": 200, "employments": parse(r.json())}
                break
            if r.status_code in (429, 503):
                time.sleep(2 ** attempt); continue
            rec = {"orcid": oid, "status": r.status_code, "employments": []}
            break
        except requests.RequestException:
            time.sleep(2 ** attempt)
    else:
        return
    with lock, open(CACHE, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

t0 = time.time()
with ThreadPoolExecutor(8) as ex:
    for i, _ in enumerate(ex.map(fetch, todo), 1):
        if i % 500 == 0:
            print(f"{i:,} / {len(todo):,}  {time.time()-t0:.0f}s", flush=True)
print("ORCID DONE")
