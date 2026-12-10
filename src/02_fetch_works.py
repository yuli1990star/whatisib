#!/usr/bin/env python3
"""
Step 1 -- Fetch the full corpus from OpenAlex into JSONL.

Two things worth noticing:

1. We keep `authorships` and `referenced_works`. Neither is needed for the
   semantic map. `authorships` is what makes the scholar directory a free
   byproduct instead of a second project; `referenced_works` is what makes
   the citation-flow chapter possible. Fetching them now costs nothing
   extra; going back for them later means re-running everything.

2. Abstracts arrive as an inverted index ({word: [positions]}) and are
   reconstructed here. Records whose abstract is missing or too short are
   kept but flagged, so step 03 can decide what to patch from Semantic
   Scholar rather than silently dropping half of Elsevier.

Output:
    data/works_raw/{ABBREV}.jsonl     one JSON object per line
    data/fetch_manifest.json          what was fetched, when, how many

Usage:
    python src/02_fetch_works.py
    python src/02_fetch_works.py --only JIBS,SMJ     # resume / test run
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "config" / "sources_resolved.json"
OUTDIR = ROOT / "data" / "works_raw"
MANIFEST = ROOT / "data" / "fetch_manifest.json"

API = "https://api.openalex.org"
API_KEY = os.environ.get("OPENALEX_API_KEY", "")
MAILTO = os.environ.get("OPENALEX_MAILTO", "")

START_YEAR = 1970
END_YEAR = 2026

# Ask only for what we use. Keeps payloads small and the bill down.
SELECT = ",".join([
    "id", "doi", "title", "display_name", "publication_year",
    "publication_date", "type", "language",
    "abstract_inverted_index",
    "authorships",              # -> directory
    "cited_by_count", "counts_by_year",
    "referenced_works",         # -> citation flows
    "primary_location", "biblio",
])


def _params(extra=None):
    p = {}
    if API_KEY:
        p["api_key"] = API_KEY
    if MAILTO:
        p["mailto"] = MAILTO
    if extra:
        p.update(extra)
    return p


def get(url, params=None, retries=5):
    for attempt in range(retries):
        try:
            r = requests.get(url, params=_params(params), timeout=90)
            if r.status_code == 429:
                wait = 2 ** attempt
                print(f"      rate limited, sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if attempt == retries - 1:
                raise
            print(f"      retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    return None


def reconstruct_abstract(inv):
    """OpenAlex stores abstracts inverted: {word: [pos, pos, ...]}."""
    if not inv:
        return None
    positions = []
    for word, idxs in inv.items():
        for i in idxs:
            positions.append((i, word))
    if not positions:
        return None
    positions.sort()
    return " ".join(w for _, w in positions)


def slim(w, abbrev):
    """Flatten one OpenAlex work into the record the pipeline actually uses."""
    abstract = reconstruct_abstract(w.get("abstract_inverted_index"))
    authors = []
    for a in w.get("authorships", []):
        author = a.get("author") or {}
        insts = a.get("institutions") or []
        authors.append({
            "author_id": (author.get("id") or "").rsplit("/", 1)[-1] or None,
            "name": author.get("display_name"),
            "orcid": author.get("orcid"),
            "position": a.get("author_position"),
            "is_corresponding": a.get("is_corresponding"),
            "institutions": [{
                "inst_id": (i.get("id") or "").rsplit("/", 1)[-1] or None,
                "name": i.get("display_name"),
                "ror": i.get("ror"),
                "country": i.get("country_code"),
                "type": i.get("type"),
            } for i in insts],
            "raw_affiliation": (a.get("raw_affiliation_strings") or [None])[0],
        })

    return {
        "work_id": w["id"].rsplit("/", 1)[-1],
        "doi": w.get("doi"),
        "journal": abbrev,
        "title": w.get("title") or w.get("display_name"),
        "year": w.get("publication_year"),
        "date": w.get("publication_date"),
        "type": w.get("type"),
        "language": w.get("language"),
        "abstract": abstract,
        "abstract_words": len(abstract.split()) if abstract else 0,
        "needs_abstract_patch": (not abstract) or len(abstract.split()) < 40,
        "authors": authors,
        "n_authors": len(authors),
        "cited_by_count": w.get("cited_by_count", 0),
        "counts_by_year": w.get("counts_by_year", []),
        "referenced_works": [r.rsplit("/", 1)[-1]
                             for r in (w.get("referenced_works") or [])],
        "volume": (w.get("biblio") or {}).get("volume"),
        "issue": (w.get("biblio") or {}).get("issue"),
        "first_page": (w.get("biblio") or {}).get("first_page"),
    }


def fetch_journal(abbrev, source_id, types="article", append=False):
    """Cursor-paginate one journal. OpenAlex caps offset pagination at 10k
    records, so cursor paging is not optional here -- SMJ alone blows past it."""
    out_path = OUTDIR / f"{abbrev}.jsonl"
    cursor, n, n_missing = "*", 0, 0

    seen = set()
    if append and out_path.exists():
        seen = {json.loads(l)["work_id"] for l in out_path.open(encoding="utf-8")}
    with out_path.open("a" if append else "w", encoding="utf-8") as fh:
        while True:
            data = get(f"{API}/works", {
                "filter": (f"primary_location.source.id:{source_id},"
                           f"type:{types},"
                           f"publication_year:{START_YEAR}-{END_YEAR}"),
                "select": SELECT,
                "per_page": 200,
                "cursor": cursor,
            })
            results = data.get("results", [])
            if not results:
                break
            for w in results:
                rec = slim(w, abbrev)
                if rec["work_id"] in seen:
                    continue
                n_missing += rec["needs_abstract_patch"]
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
            print(f"      {n} records", end="\r", file=sys.stderr)
            cursor = data.get("meta", {}).get("next_cursor")
            if not cursor:
                break
            time.sleep(0.15)

    return {"n": n, "n_needs_patch": n_missing, "path": str(out_path)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=str, default=None,
                    help="comma-separated abbrevs, e.g. JIBS,SMJ")
    ap.add_argument("--types", type=str, default="article",
                    help="OpenAlex work types, e.g. article or review (OpenAlex files some research articles as review)")
    ap.add_argument("--append", action="store_true", help="add to the existing files instead of replacing them")
    args = ap.parse_args()

    if not SOURCES.exists():
        sys.exit("Run 00_resolve_sources.py first (and verify its output).")
    sources = json.loads(SOURCES.read_text())

    wanted = set(args.only.split(",")) if args.only else set(sources)
    OUTDIR.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for abbrev, s in sources.items():
        if abbrev not in wanted:
            continue
        print(f"\n[{abbrev}] {s['display_name']}")
        info = fetch_journal(abbrev, s["openalex_id"], args.types, args.append)
        if args.append:
            old = manifest.get(abbrev, {})
            info = {**info, "n": old.get("n", 0) + info["n"], "n_needs_patch": old.get("n_needs_patch", 0) + info["n_needs_patch"],
                    "types": sorted(set(old.get("types", ["article"])) | {args.types})}
        pct = 100 * (1 - info["n_needs_patch"] / info["n"]) if info["n"] else 0
        print(f"      done: {info['n']} records, "
              f"{pct:.1f}% with usable abstract")
        manifest[abbrev] = {
            **info,
            "group": s["group"],
            "openalex_id": s["openalex_id"],
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "abstract_pct": round(pct, 1),
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2))

    total = sum(v["n"] for v in manifest.values())
    patch = sum(v["n_needs_patch"] for v in manifest.values())
    print(f"\nCorpus: {total} articles, {patch} need an abstract patch.")
    print(f"Manifest: {MANIFEST}")


if __name__ == "__main__":
    main()
