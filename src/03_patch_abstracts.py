#!/usr/bin/env python3
"""
Step 1b: fill missing abstracts.

Order of sources for each OpenAlex record:
  1. OpenAlex's own abstract (if >= 40 words)
  2. Scopus CSV exports (matched by DOI, then by normalised title)
  3. Semantic Scholar batch API (by DOI), for whatever is still missing
  4. OpenAIRE Graph (data/openaire_abstracts.json, from 03c_openaire_abstracts.py), for whatever is still missing

Writes data/abstracts.jsonl: work_id, abstract, abstract_source.
Semantic Scholar responses are cached in data/s2_cache.jsonl so re-runs
never repeat a request.
"""

import csv
import glob
import json
import os
import re
import sys
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "works_raw")
SCOPUS = os.path.join(ROOT, "data", "scopus_csv")
OUT = os.path.join(ROOT, "data", "abstracts.jsonl")
CACHE = os.path.join(ROOT, "data", "s2_cache.jsonl")
MINW = 40

csv.field_size_limit(10**9)


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:80]


def clean_scopus(a):
    """Strip the publisher copyright tail Scopus appends to abstracts."""
    if not a or a.startswith("[No abstract"):
        return None
    a = re.split(r"\s*(©|\(c\)|Copyright ©)\s*\d{4}", a)[0].strip()
    return a if len(a.split()) >= MINW else None


def load_scopus():
    by_doi, by_title = {}, {}
    for f in sorted(glob.glob(os.path.join(SCOPUS, "*.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            a = clean_scopus(r.get("Abstract"))
            if not a:
                continue
            if r.get("DOI"):
                by_doi[r["DOI"].lower()] = a
            by_title[norm_title(r.get("Title"))] = a
    return by_doi, by_title


def load_cache():
    c = {}
    if os.path.exists(CACHE):
        for l in open(CACHE):
            d = json.loads(l)
            c[d["doi"]] = d.get("abstract")
    return c


def s2_batch(dois, cache):
    todo = [d for d in dois if d not in cache]
    print(f"Semantic Scholar: {len(todo)} DOIs to query "
          f"({len(dois) - len(todo)} cached)")
    with open(CACHE, "a") as fh:
        for i in range(0, len(todo), 500):
            chunk = todo[i:i + 500]
            for attempt in range(8):
                r = requests.post(
                    "https://api.semanticscholar.org/graph/v1/paper/batch",
                    params={"fields": "abstract"},
                    json={"ids": ["DOI:" + d for d in chunk]},
                    timeout=120)
                if r.status_code == 200:
                    break
                time.sleep(5 * (attempt + 1))
            else:
                print(f"  chunk {i} failed ({r.status_code}); will retry next run")
                continue
            for doi, p in zip(chunk, r.json()):
                a = (p or {}).get("abstract")
                a = a if a and len(a.split()) >= MINW else None
                cache[doi] = a
                fh.write(json.dumps({"doi": doi, "abstract": a}) + "\n")
            got = sum(1 for d in chunk if cache.get(d))
            print(f"  {i + len(chunk)}/{len(todo)}  (+{got} in this chunk)")
            time.sleep(3)


def main():
    sc_doi, sc_title = load_scopus()
    print(f"Scopus abstracts loaded: {len(sc_doi)} by DOI")
    cache = load_cache()

    records, missing_dois = [], []
    for f in sorted(glob.glob(os.path.join(RAW, "*.jsonl"))):
        for l in open(f):
            w = json.loads(l)
            doi = (w.get("doi") or "").replace("https://doi.org/", "").lower()
            if not w["needs_abstract_patch"]:
                ab, src = w["abstract"], "openalex"
            elif doi in sc_doi:
                ab, src = sc_doi[doi], "scopus"
            elif norm_title(w["title"]) in sc_title:
                ab, src = sc_title[norm_title(w["title"])], "scopus"
            else:
                ab, src = None, None
                if doi:
                    missing_dois.append(doi)
            records.append([w["work_id"], doi, ab, src])

    s2_batch(missing_dois, cache)

    oa_f = os.path.join(os.path.dirname(OUT), "openaire_abstracts.json")
    oaire = json.load(open(oa_f)) if os.path.exists(oa_f) else {}
    n = {"openalex": 0, "scopus": 0, "s2": 0, "openaire": 0, None: 0}
    with open(OUT, "w") as fh:
        for wid, doi, ab, src in records:
            if ab is None and cache.get(doi):
                ab, src = cache[doi], "s2"
            if ab is None and oaire.get(wid):
                ab, src = oaire[wid], "openaire"
            n[src] += 1
            fh.write(json.dumps({"work_id": wid, "abstract": ab,
                                 "abstract_source": src}) + "\n")
    tot = sum(n.values())
    print(f"\nTotal {tot}: openalex {n['openalex']}, scopus {n['scopus']}, "
          f"semantic scholar {n['s2']}, still missing {n[None]} "
          f"({100 * n[None] / tot:.1f}%)")


if __name__ == "__main__":
    main()
