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
DES = [(("quantitative", "experiment"), "Quantitative"), (("qualitative",), "Qualitative"), (("mixed",), "Mixed methods"), (("conceptual",), "Conceptual"),
       (("review",), "Review"), (("formal_model",), "Formal model")]
ser = {lab: [round(c) for c, n in roll(lambda r, k=k: r["design"] in k)] for k, lab in DES}
ser["Other"] = [sum(1 for z in (y - 1, y, y + 1) for r in byY.get(z, []) if r["design"] in ("meta_analysis", "other")) for y in YRS]
out["design"] = {"x": YRS, "series": ser}
# 2 data type (empirical papers)
DT = [("archival", "Archival data"), ("survey", "Survey"), ("case_study", "Case study"), ("interviews", "Interviews"), ("text", "Text analysis"), ("experiment", "Experiment")]
out["data"] = {"x": YRS, "series": {lab: [round(100 * c / max(1, n), 1) / 100 for c, n in roll(lambda r, k=k: k in (r.get("data") or []), EMP)] for k, lab in DT}}
# 3 countries whose data empirical papers use, by year (a paper counts once for each country it names)
dat = Counter(c for r in ok.values() if EMP(r) for c in set(r.get("countries") or []))
top = [c for c, _ in dat.most_common(12)]
rows = {c: [] for c in top}; rows["_other"] = []
for y in YRS:
    cnt = Counter(c for z in (y - 1, y, y + 1) for r in byY.get(z, []) if EMP(r) for c in set(r.get("countries") or []))
    for c in top: rows[c].append(cnt[c])
    rows["_other"].append(sum(v for c, v in cnt.items() if c not in top))
out["where"] = {"x": YRS, "codes": top, "series": rows, "n": sum(dat.values())}
# 4 single vs multi-country
known = lambda r: EMP(r) and ncount(r) >= 1
out["multi"] = {"x": YRS, "single": [c / max(1, n) for c, n in roll(lambda r: ncount(r) == 1, known)],
                "multi": [c / max(1, n) for c, n in roll(lambda r: ncount(r) >= 2, known)],
                "china": [c / max(1, n) for c, n in roll(lambda r: (r.get("countries") or []) == ["CN"], known)],
                "n": sum(1 for r in ok.values() if known(r))}
# 5 causal identification strategies among quantitative papers (empirical designs with statistical analysis)
import re
RX = {"synth": re.compile(r"synthetic control", re.I), "rct": re.compile(r"randomi[sz]ed|field experiment", re.I)}
ID = [("panel_fe", "Panel fixed effects"), ("rct", "Randomized experiment"), ("did", "Difference in differences"), ("iv", "Instrumental variables"),
      ("matching", "Matching"), ("natural_experiment", "Natural experiment"), ("event_study", "Event study"), ("rdd", "Regression discontinuity"), ("synth", "Synthetic control")]
def has(i, k):
    r = ok[i]
    if k == "synth": return bool(RX["synth"].search((W[i].get("abstract") or "") + " " + W[i]["title"]))
    if k == "rct": return r["design"] == "experiment" or bool(RX["rct"].search(W[i].get("abstract") or ""))
    return k in (r.get("identification") or [])
QUANT = [i for i, r in ok.items() if r["design"] in ("quantitative", "mixed", "experiment")]
WIN = list(range(1990, 2025, 5))
def win(y): return (y - 1990) // 5
cnt = {k: [0] * len(WIN) for k, _ in ID}; tot = [0] * len(WIN); anyc = [0] * len(WIN)
for i in QUANT:
    w = win(W[i]["year"]); tot[w] += 1; hit = False
    for k, _ in ID:
        if has(i, k): cnt[k][w] += 1; hit = True
    anyc[w] += hit
out["ident"] = {"windows": [f"{a} to {a + 4}" for a in WIN], "names": [l for _, l in ID], "tot": tot, "any": anyc,
                "counts": [cnt[k] for k, _ in ID], "share": [[c / max(1, t) for c, t in zip(cnt[k], tot)] for k, _ in ID]}
# 6 by area (map region), 2010 to 2024
reg = {}
for l in open(D / "map_layout.jsonl"):
    x = json.loads(l); reg[x["work_id"]] = x["region"]
ar = defaultdict(lambda: [0, [0] * len(ID)])
for i in QUANT:
    if W[i]["year"] < 2010 or i not in reg: continue
    a = ar[reg[i]]; a[0] += 1
    for j, (k, _) in enumerate(ID):
        if has(i, k): a[1][j] += 1
out["ident_area"] = {str(k): {"n": v[0], "c": v[1]} for k, v in ar.items()}
json.dump(out, open(D / "site" / "methods.json", "w"))
print(out["n_papers"], len(QUANT), out["ident"]["any"], out["ident"]["tot"])
