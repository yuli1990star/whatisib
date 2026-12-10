#!/usr/bin/env python3
"""
Step 0b -- THE GO / NO-GO CHECK. Run this before writing any other code.

Answers one question per journal: how many research articles does OpenAlex
have, and what share of them carry a usable abstract?

Why this matters: the whole pipeline runs on title+abstract embeddings. A
journal with 30% abstract coverage cannot be analysed from OpenAlex alone.
Elsevier does not deposit abstracts to Crossref, so JWB / IBR / JIM are the
ones at risk. If coverage is bad, you have three fallbacks, in order of
effort:

  1. Semantic Scholar Academic Graph API (free, has abstracts for many
     Elsevier papers, batch endpoint takes DOIs)
  2. Elsevier ScienceDirect / Scopus API with an institutional
     token (full coverage, needs a TDM agreement)
  3. Drop the journal and say so in the limitations section

Sampling, not full download: this uses group_by so it costs a handful of
API calls, not thousands.

Usage:
    python src/01_diagnose_coverage.py
    python src/01_diagnose_coverage.py --sample 200   # deeper abstract check
"""

import argparse
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "config" / "sources_resolved.json"
REPORT = ROOT / "data" / "coverage_report.json"

API = "https://api.openalex.org"
API_KEY = os.environ.get("OPENALEX_API_KEY", "")
MAILTO = os.environ.get("OPENALEX_MAILTO", "")

START_YEAR = 1970
END_YEAR = 2026


def _params(extra=None):
    p = {}
    if API_KEY:
        p["api_key"] = API_KEY
    if MAILTO:
        p["mailto"] = MAILTO
    if extra:
        p.update(extra)
    return p


def get(url, params=None, retries=4):
    for attempt in range(retries):
        try:
            r = requests.get(url, params=_params(params), timeout=60)
            if r.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if attempt == retries - 1:
                raise
            print(f"    retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    return None


def base_filter(source_id):
    return (f"primary_location.source.id:{source_id},"
            f"type:article,"
            f"publication_year:{START_YEAR}-{END_YEAR}")


def count_by_year(source_id):
    data = get(f"{API}/works", {
        "filter": base_filter(source_id),
        "group_by": "publication_year",
        "per_page": 200,
    })
    return {int(g["key"]): g["count"] for g in data.get("group_by", [])
            if g["key"].isdigit()}


def abstract_sample(source_id, n):
    """Pull a sample of records and measure real abstract availability.
    OpenAlex has no 'has_abstract' filter you can trust across versions, so
    we look at the actual field."""
    have, total, by_decade = 0, 0, defaultdict(lambda: [0, 0])
    cursor = "*"
    while total < n:
        data = get(f"{API}/works", {
            "filter": base_filter(source_id),
            "select": "id,publication_year,abstract_inverted_index",
            "per_page": min(200, n - total),
            "cursor": cursor,
        })
        results = data.get("results", [])
        if not results:
            break
        for w in results:
            total += 1
            dec = (w.get("publication_year") or 0) // 10 * 10
            by_decade[dec][1] += 1
            inv = w.get("abstract_inverted_index")
            if inv and sum(len(v) for v in inv.values()) >= 40:
                have += 1
                by_decade[dec][0] += 1
        cursor = data.get("meta", {}).get("next_cursor")
        if not cursor:
            break
        time.sleep(0.15)
    return have, total, dict(by_decade)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=400,
                    help="records per journal for the abstract check")
    args = ap.parse_args()

    if not SOURCES.exists():
        sys.exit("Run 00_resolve_sources.py first (and verify its output).")
    sources = json.loads(SOURCES.read_text())

    report, grand_total = {}, 0
    print(f"{'JRNL':<8}{'GROUP':<18}{'ARTICLES':>9}{'ABSTRACT %':>12}   VERDICT")
    print("-" * 72)

    for abbrev, s in sources.items():
        sid = s["openalex_id"]
        years = count_by_year(sid)
        n_articles = sum(years.values())
        have, sampled, by_decade = abstract_sample(sid, args.sample)
        pct = 100 * have / sampled if sampled else 0
        grand_total += n_articles

        if pct >= 85:
            verdict = "OK"
        elif pct >= 50:
            verdict = "PATCH (Semantic Scholar)"
        else:
            verdict = "BLOCKED -> Scopus/SD API"

        print(f"{abbrev:<8}{s['group']:<18}{n_articles:>9}{pct:>11.1f}%   {verdict}")

        report[abbrev] = {
            "openalex_id": sid,
            "group": s["group"],
            "publisher": s.get("publisher"),
            "n_articles": n_articles,
            "abstract_pct": round(pct, 1),
            "sampled": sampled,
            "verdict": verdict,
            "by_year": years,
            "abstract_by_decade": {
                str(d): {"with_abstract": v[0], "n": v[1]}
                for d, v in sorted(by_decade.items())
            },
        }
        time.sleep(0.2)

    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2))
    print("-" * 72)
    print(f"{'TOTAL':<8}{'':<18}{grand_total:>9}")
    print(f"\nFull report: {REPORT}")
    print("\nRead the by-decade breakdown before deciding on start_year --")
    print("pre-1990 abstracts are patchy almost everywhere, and truncating")
    print("the early years is usually cheaper than fighting for them.")


if __name__ == "__main__":
    main()
