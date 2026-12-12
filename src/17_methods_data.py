"""Chart data for the chapter on methods and data (data/site/methods.json). Counts and shares only, no abstracts.
Input: data/methods/merged.json (fields read by a model from each IB paper's abstract; see data/methods/instructions.md)."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from ibdef import is_ib
D = ROOT / "data"
ex = set(json.load(open(D / "exclude_ids.json")))
S = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
W = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] not in ex and is_ib(w, S.get(w["work_id"])): W[w["work_id"]] = w
R = json.load(open(D / "methods" / "merged.json"))
YRS = list(range(1990, 2025))
ok = {i: r for i, r in R.items() if i in W and r.get("design") and 1990 <= W[i]["year"] <= 2024}
byY = defaultdict(list)
for i, r in ok.items(): byY[W[i]["year"]].append(r)
def roll(f, pool=None):
    """share of papers (in `pool`, default all) satisfying f, 3-year window; also the counts"""
    out = []
    for y in YRS:
        rs = [r for z in (y - 1, y, y + 1) for r in byY.get(z, [])]
        if pool: rs = [r for r in rs if pool(r)]
        out.append((sum(1 for r in rs if f(r)), len(rs)))
    return out
EMP = lambda r: r["design"] in ("quantitative", "qualitative", "mixed", "experiment")
def ncount(r):
    cs = len(r.get("countries") or []); n = r.get("n_countries") or 0
    return max(cs, n)
out = {"n_papers": len(ok), "n_all": len(W), "n_noabs": sum(1 for w in W.values() if not (w.get("abstract") or "").strip())}
# 1 design
DES = [("quantitative", "Quantitative"), ("qualitative", "Qualitative"), ("mixed", "Mixed methods"), ("conceptual", "Conceptual"),
       ("review", "Review"), ("formal_model", "Formal model"), ("experiment", "Experiment")]
ser = {lab: [round(c) for c, n in roll(lambda r, k=k: r["design"] == k)] for k, lab in DES}
ser["Other"] = [sum(1 for z in (y - 1, y, y + 1) for r in byY.get(z, []) if r["design"] in ("meta_analysis", "other")) for y in YRS]
out["design"] = {"x": YRS, "series": ser}
# 2 data type (empirical papers)
DT = [("archival", "Archival data"), ("survey", "Survey"), ("case_study", "Case study"), ("interviews", "Interviews"), ("text", "Text analysis"), ("experiment", "Experiment")]
out["data"] = {"x": YRS, "series": {lab: [round(100 * c / max(1, n), 1) / 100 for c, n in roll(lambda r, k=k: k in (r.get("data") or []), EMP)] for k, lab in DT}}
# 3 where the data come from vs where authors are
dat = Counter(); nd = 0
for i, r in ok.items():
    if not EMP(r) or not r.get("countries"): continue
    nd += 1
    for c in set(r["countries"]): dat[c] += 1
aut = Counter(); na = 0
for i in ok:
    if not EMP(ok[i]) or not ok[i].get("countries"): continue
    cs = {inst.get("country") for a in W[i]["authors"] for inst in a.get("institutions") or [] if inst.get("country")}
    if not cs: continue
    na += 1
    for c in cs: aut[c] += 1
top = [c for c, _ in dat.most_common(15)]
out["where"] = {"codes": top, "data": [dat[c] / nd for c in top], "auth": [aut[c] / na for c in top], "nd": nd, "na": na}
# 4 single vs multi-country
known = lambda r: EMP(r) and ncount(r) >= 1
out["multi"] = {"x": YRS, "single": [c / max(1, n) for c, n in roll(lambda r: ncount(r) == 1, known)],
                "multi": [c / max(1, n) for c, n in roll(lambda r: ncount(r) >= 2, known)],
                "china": [c / max(1, n) for c, n in roll(lambda r: (r.get("countries") or []) == ["CN"], known)],
                "n": sum(1 for r in ok.values() if known(r))}
# 5 theories
TOP = ["institutional theory", "resource-based view", "transaction cost economics", "internalization theory", "cultural dimensions",
       "organizational learning", "social network theory", "agency theory", "dynamic capabilities", "uppsala model"]
th = Counter(t for r in ok.values() for t in r.get("theories") or [])
out["theory"] = {"x": YRS, "series": {t: [c / max(1, n) for c, n in roll(lambda r, t=t: t in (r.get("theories") or []))] for t in TOP},
                 "any": [c / max(1, n) for c, n in roll(lambda r: bool(r.get("theories")))]}
# 6 identification (lower bound), empirical quantitative papers
ID = [("panel_fe", "Fixed effects"), ("sem", "Structural equation models"), ("multilevel", "Multilevel models"), ("event_study", "Event study"),
      ("did", "Difference in differences"), ("iv", "Instrumental variables"), ("matching", "Matching"), ("natural_experiment", "Natural experiment")]
out["ident"] = {"x": YRS, "series": {lab: [c / max(1, n) for c, n in roll(lambda r, k=k: k in (r.get("identification") or []), lambda r: r["design"] in ("quantitative", "mixed"))] for k, lab in ID}}
json.dump(out, open(D / "site" / "methods.json", "w"))
print(out["n_papers"], out["n_noabs"], {k: (round(v[0], 2) if isinstance(v, list) else v) for k, v in out["multi"].items() if k != "x"})
