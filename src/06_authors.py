"""Aggregate authors from the clean corpus.

Output data/authors.jsonl, one line per OpenAlex author id:
  author_id, name, orcid, n_papers, n_by_group, n_by_journal,
  first_year, last_year, latest_inst (name, country, ror, year),
  cites_in_corpus, work_ids
Affiliation is the one on the author's most recent paper in our corpus,
not a claim about where the person works today.
"""
import json
from collections import defaultdict, Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus.jsonl"
OUT = ROOT / "data" / "authors.jsonl"

IB_GROUPS = {"ib_anchor", "ib_corpus"}

authors = {}
for line in open(CORPUS):
    w = json.loads(line)
    for a in w["authors"]:
        aid = a.get("author_id")
        if not aid:
            continue
        r = authors.get(aid)
        if r is None:
            r = authors[aid] = {
                "author_id": aid, "names": Counter(), "orcid": None,
                "n_by_group": Counter(), "n_by_journal": Counter(),
                "years": [], "cites": 0, "work_ids": [], "insts": [],
            }
        r["names"][a["name"]] += 1
        if a.get("orcid"):
            r["orcid"] = a["orcid"]
        r["n_by_group"][w["group"]] += 1
        r["n_by_journal"][w["journal"]] += 1
        r["years"].append(w["year"])
        r["cites"] += w.get("cited_by_count") or 0
        r["work_ids"].append(w["work_id"])
        for inst in a.get("institutions") or []:
            r["insts"].append((w["year"], inst.get("name"), inst.get("country"), inst.get("ror")))

n_ib = 0
with open(OUT, "w") as f:
    for r in authors.values():
        insts = sorted(r["insts"], key=lambda t: t[0])
        latest = None
        if insts:
            y = insts[-1][0]
            same = [t for t in insts if t[0] == y]
            name, country, ror = Counter((t[1], t[2], t[3]) for t in same).most_common(1)[0][0]
            latest = {"name": name, "country": country, "ror": ror, "year": y}
        n_ib_papers = sum(v for k, v in r["n_by_group"].items() if k in IB_GROUPS)
        n_ib += n_ib_papers > 0
        rec = {
            "author_id": r["author_id"],
            "name": r["names"].most_common(1)[0][0],
            "orcid": r["orcid"],
            "n_papers": len(r["work_ids"]),
            "n_ib_journal_papers": n_ib_papers,
            "n_by_group": dict(r["n_by_group"]),
            "n_by_journal": dict(r["n_by_journal"]),
            "first_year": min(r["years"]),
            "last_year": max(r["years"]),
            "latest_inst": latest,
            "cites_in_corpus": r["cites"],
            "work_ids": r["work_ids"],
        }
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

print(f"authors: {len(authors):,}; with >=1 IB-journal paper: {n_ib:,}")
