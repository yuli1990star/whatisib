"""Data for the home-page prototypes in /lab/: country co-authorship by year, institutions by year."""
import json, sys, itertools
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import ibdef
D = Path(__file__).resolve().parents[1] / "data"
S = {}
for l in open(D / "scores.jsonl"):
    r = json.loads(l); S[r["work_id"]] = r
excl = set(json.load(open(D / "exclude_ids.json")))
papers = []
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in excl or not w.get("year"): continue
    if not ibdef.is_ib(w, S.get(w["work_id"])): continue
    cs, insts = set(), set()
    for a in w["authors"]:
        for i in a.get("institutions") or []:
            if i.get("country"): cs.add(i["country"])
            if i.get("inst_id"): insts.add((i["inst_id"], i.get("name"), i.get("country")))
    papers.append((w["year"], cs, insts))
print("IB papers", len(papers))
json.dump([[y, sorted(c), sorted(i[0] for i in ins)] for y, c, ins in papers], open("lab/_papers.json", "w"))
allinst = {}
for _, _, ins in papers:
    for i in ins: allinst[i[0]] = i
json.dump(allinst, open("lab/_insts.json", "w"))
print("institutions", len(allinst))
