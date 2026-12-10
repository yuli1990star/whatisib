#!/usr/bin/env python3
"""
Step 0a -- Resolve journal names to OpenAlex source IDs.

Never hard-code ISSNs you half-remember. This script asks OpenAlex, shows
you the candidates, and writes config/sources_resolved.json.

Usage:
    export OPENALEX_API_KEY="..."      # required since Feb 2026
    export OPENALEX_MAILTO="you@example.org"
    python src/00_resolve_sources.py

Then OPEN config/sources_resolved.json and check every line before running
step 01. A wrong source ID here silently poisons everything downstream.
"""

import json
import os
import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "journals.yaml"
OUT = ROOT / "config" / "sources_resolved.json"

API = "https://api.openalex.org"
API_KEY = os.environ.get("OPENALEX_API_KEY", "")
MAILTO = os.environ.get("OPENALEX_MAILTO", "")


def _params(extra=None):
    """OpenAlex auth. The API moved to keyed, usage-priced access in Feb 2026;
    the mailto 'polite pool' param is still honoured. If your key is rejected
    as a query param, check the current docs -- header auth may be required."""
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
                wait = 2 ** attempt
                print(f"    rate limited, sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if attempt == retries - 1:
                raise
            print(f"    retry {attempt + 1}: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    return None


def search_source(name, n=4):
    data = get(f"{API}/sources", {"search": name, "per_page": n})
    out = []
    for s in data.get("results", []):
        out.append({
            "openalex_id": s["id"].rsplit("/", 1)[-1],
            "display_name": s.get("display_name"),
            "issn_l": s.get("issn_l"),
            "issn": s.get("issn"),
            "publisher": s.get("host_organization_name"),
            "works_count": s.get("works_count"),
            "type": s.get("type"),
        })
    return out


def main():
    if not API_KEY:
        print("WARNING: OPENALEX_API_KEY is not set. Requests may be refused.\n",
              file=sys.stderr)

    cfg = yaml.safe_load(CONFIG.read_text())
    groups = ["ib_anchor", "ib_corpus", "strategy_anchor", "reference_anchors", "comparison"]

    resolved = {}
    for group in groups:
        for j in cfg.get(group, []):
            abbrev, name = j["abbrev"], j["name"]
            print(f"\n=== {abbrev}: {name}  [{group}]")
            cands = search_source(name)
            if not cands:
                print("    !! NO MATCH -- resolve by hand")
                continue
            for i, c in enumerate(cands):
                flag = " <-- picked" if i == 0 else ""
                print(f"    [{i}] {c['display_name']}  "
                      f"issn_l={c['issn_l']}  pub={c['publisher']}  "
                      f"works={c['works_count']}{flag}")
            top = cands[0]
            resolved[abbrev] = {
                "abbrev": abbrev,
                "config_name": name,
                "group": group,
                "publisher_hint": j.get("publisher"),
                **top,
                "alternatives": cands[1:],
            }
            time.sleep(0.2)

    OUT.write_text(json.dumps(resolved, indent=2, ensure_ascii=False))
    print(f"\nWrote {OUT}")
    print("\n>>> NOW VERIFY BY HAND. Check three things per journal:")
    print("    1. display_name is the journal you meant")
    print("    2. publisher matches your expectation")
    print("    3. works_count is plausible (JIBS ~4-5k, SMJ ~4-5k, ASQ ~3k)")
    print("    If [0] is wrong, promote the right entry from 'alternatives'.")


if __name__ == "__main__":
    main()
