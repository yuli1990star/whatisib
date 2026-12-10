"""Datasets for the chapters and explore tools. Writes data/site/*.json (all public-safe: counts,
shares, ids, no abstracts).

growth.json      IB papers per year, by IB journal and 'other journals'
areas.json       share of IB papers in each of the 10 areas, by 5-year window
citations.json   where IB papers' references go (among the 21 journals), by 5-year window;
                 and the share of SMJ papers' references that go to IB journals
lifecycle.json   topic shares by 5-year window, with change between 1995-2004 and 2015-2024
geography.json   author-country regions by 5-year window; cross-country co-authorship; team size
journals.json    per IB journal: area mix, similarity to SMJ by window, median citations
flags.json       per mapped paper: high impact, foundational, recent, rising topic, bridge
"""
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"; OUT = D / "site"; OUT.mkdir(exist_ok=True)
IBJ = ["JIBS", "JWB", "IBR", "MIR", "JIM", "GSJ", "JIBP"]
DISC = {"AER": "Economics", "JM": "Marketing", "JF": "Finance", "JAP": "Org. behaviour"}
MGMT = ["AMJ", "AMR", "ASQ", "OrgSci", "MS", "JOM", "SEJ", "JMS", "StratSci"]
W0, W1 = 1975, 2020                       # 5-year windows 1975-79 ... 2020-24 (2025-26 partial, left out)
wins = list(range(W0, W1 + 1, 5))
wi = lambda y: (y - W0) // 5 if W0 <= y <= W1 + 4 else None

ex = set(json.load(open(D / "exclude_ids.json")))
S = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
corpus = [json.loads(l) for l in open(D / "corpus.jsonl")]
import sys; sys.path.insert(0, str(ROOT / "src"))
from ibdef import is_ib as _is_ib
def is_ib(w):
    return _is_ib(w, S.get(w["work_id"]))
IB = [w for w in corpus if w["work_id"] not in ex and is_ib(w)]
ibset = {w["work_id"] for w in IB}
L = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "map_layout.jsonl")}
L = {k: v for k, v in L.items() if k in ibset}

labels = json.load(open(D / "topic_labels.json"))
TD = json.load(open(D / "topic_details.json"))

# journal of every work we fetched (for references)
jof = {}
for f in (D / "works_raw").glob("*.jsonl"):
    for l in open(f):
        w = json.loads(l); jof[w["work_id"]] = w["journal"]

def dump(name, obj):
    json.dump(obj, open(OUT / name, "w"), separators=(",", ":"))

# ---- growth
years = list(range(1970, 2027))
g = {j: [0] * len(years) for j in IBJ + ["Other journals"]}
for w in IB:
    k = w["journal"] if w["journal"] in IBJ else "Other journals"
    g[k][w["year"] - 1970] += 1
dump("growth.json", {"years": years, "series": g, "partial_year": 2026})

# ---- areas
area_n = np.zeros((10, len(wins)))
for w in IB:
    r = L.get(w["work_id"]); k = wi(w["year"])
    if r and k is not None: area_n[r["region"], k] += 1
tot = area_n.sum(0)
dump("areas.json", {"windows": wins, "areas": [labels["regions"][str(a)] for a in range(10)],
                    "colours": labels["region_colours"],
                    "share": [[round(float(x), 4) for x in row] for row in (area_n / np.maximum(tot, 1))],
                    "n": tot.astype(int).tolist()})

# ---- citations
def bucket(j):
    if j in IBJ: return "IB journals"
    if j == "SMJ" or j == "StratSci": return "Strategy (SMJ, Strategy Science)"
    if j in DISC: return DISC[j]
    if j in MGMT: return "Other management"
    return None
cats = ["IB journals", "Strategy (SMJ, Strategy Science)", "Other management", "Economics", "Finance", "Marketing", "Org. behaviour"]
cit = {c: [0] * len(wins) for c in cats}; covered = [0] * len(wins); allrefs = [0] * len(wins)
for w in IB:
    k = wi(w["year"])
    if k is None or w["journal"] not in IBJ: continue
    for r in w["referenced_works"]:
        allrefs[k] += 1
        b = bucket(jof.get(r))
        if b: cit[b][k] += 1; covered[k] += 1
smj_to_ib = [0] * len(wins); smj_refs = [0] * len(wins)
for w in corpus:
    if w["journal"] != "SMJ" or w["work_id"] in ex: continue
    k = wi(w["year"])
    if k is None: continue
    for r in w["referenced_works"]:
        b = jof.get(r)
        if b:
            smj_refs[k] += 1; smj_to_ib[k] += b in IBJ
dump("citations.json", {"windows": wins, "cats": cats,
                        "share": {c: [round(v / covered[k], 4) if covered[k] >= 200 else None for k, v in enumerate(cit[c])] for c in cats},
                        "refs_in_corpus": covered, "refs_all": allrefs,
                        "smj_to_ib": [round(a / b, 4) if b >= 200 else None for a, b in zip(smj_to_ib, smj_refs)]})

# ---- lifecycle
tw = TD["windows"]; tidx = {y: i for i, y in enumerate(tw)}
tot_w = [0] * len(tw)
for t in TD["topics"].values():
    for i, v in enumerate(t["by_window"]): tot_w[i] += v
lc = {}
for t, d in TD["topics"].items():
    share = [round(d["by_window"][tidx[y]] / tot_w[tidx[y]], 4) if tot_w[tidx[y]] >= 50 else None for y in wins]
    early = sum(d["by_window"][tidx[y]] for y in (1995, 2000)) / sum(tot_w[tidx[y]] for y in (1995, 2000))
    late = sum(d["by_window"][tidx[y]] for y in (2015, 2020)) / sum(tot_w[tidx[y]] for y in (2015, 2020))
    lc[t] = {"label": labels["topics"][t], "region": d["region"], "n": d["n"], "share": share,
             "early": round(early, 4), "late": round(late, 4), "change": round(late - early, 4)}
dump("lifecycle.json", {"windows": wins, "topics": lc})

# ---- geography
REG = {"US": "North America", "CA": "North America"}
EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE GB NO CH IS".split())
EA = set("CN HK TW JP KR MO SG".split())
def region(c):
    if not c: return None
    if c in REG: return REG[c]
    if c in EU: return "Europe"
    if c in EA: return "East Asia"
    if c in ("AU", "NZ"): return "Oceania"
    if c in set("IN PK BD LK NP".split()): return "South Asia"
    if c in set("MY TH ID VN PH".split()): return "Southeast Asia"
    if c in set("BR MX AR CL CO PE".split()): return "Latin America"
    return "Other"
regs = ["North America", "Europe", "East Asia", "Oceania", "South Asia", "Southeast Asia", "Latin America", "Other"]
geo = np.zeros((len(regs), len(wins))); multi = [[0, 0] for _ in wins]; team = [[] for _ in wins]
for w in IB:
    k = wi(w["year"])
    if k is None: continue
    cs = []
    for a in w["authors"]:
        c = next((i.get("country") for i in a.get("institutions") or [] if i.get("country")), None)
        if c: cs.append(c)
    for c in cs:
        geo[regs.index(region(c)), k] += 1 / len(cs)          # fractional author counting
    if cs:
        multi[k][0] += 1; multi[k][1] += len(set(cs)) > 1
    team[k].append(w["n_authors"])
gt = geo.sum(0)
dump("geography.json", {"windows": wins, "regions": regs,
                        "share": [[round(float(x), 4) for x in row] for row in geo / np.maximum(gt, 1)],
                        "cross_country": [round(b / a, 4) if a else None for a, b in multi],
                        "mean_authors": [round(float(np.mean(t)), 2) if t else None for t in team]})

# ---- journals
DR = json.load(open(D / "drift.json"))
ids = json.load(open(D / "emb_ids.json")); E = np.load(D / "emb_all.npy"); row = {w: i for i, w in enumerate(ids)}
yr = {w["work_id"]: w["year"] for w in corpus}
def cen(ws):
    c = E[[row[w] for w in ws]].mean(0); return c / np.linalg.norm(c)
smj_by = defaultdict(list)
for w in corpus:
    if w["journal"] == "SMJ" and w["work_id"] in row and w["work_id"] not in ex and wi(w["year"]) is not None:
        smj_by[wi(w["year"])].append(w["work_id"])
jr = {}
for j in IBJ:
    ws = [w for w in IB if w["journal"] == j]
    mix = Counter(L[w["work_id"]]["region"] for w in ws if w["work_id"] in L)
    n = sum(mix.values())
    by = defaultdict(list)
    for w in ws:
        if w["work_id"] in row and wi(w["year"]) is not None: by[wi(w["year"])].append(w["work_id"])
    sim = [round(float(cen(by[k]) @ cen(smj_by[k])), 4) if len(by[k]) >= 30 and len(smj_by[k]) >= 30 else None for k in range(len(wins))]
    cites = [w["cited_by_count"] for w in ws if w["year"] <= 2020]
    jr[j] = {"n": len(ws), "first": min(w["year"] for w in ws), "mix": [round(mix[a] / n, 4) for a in range(10)],
             "sim_smj": sim, "median_cites": int(np.median(cites)) if cites else None}
dump("journals.json", {"windows": wins, "journals": jr, "areas": [labels["regions"][str(a)] for a in range(10)],
                       "colours": labels["region_colours"]})

# ---- theories named in titles and abstracts (dictionary, see method page)
import re
THEORIES = {
 "Institutional theory": r"institutional theory|neo-?institutional|institution[- ]based view|institutional (perspective|logic|void|distance|framework)",
 "Internalization and transaction costs": r"internali[sz]ation theory|transaction[- ]cost|internali[sz]ation advantage",
 "Knowledge-based view and learning": r"knowledge[- ]based view|organi[sz]ational learning|absorptive capacity",
 "Network theory and social capital": r"network (theory|perspective|approach)|social network|social capital",
 "Stakeholder theory and legitimacy": r"stakeholder theory|legitimacy theory|legitimacy",
 "Resource-based view": r"resource[- ]based (view|theory|perspective)|\bRBV\b",
 "Cultural dimensions (Hofstede, GLOBE)": r"hofstede|\bGLOBE\b|cultural dimension",
 "Agency theory": r"agency theory|principal[- ]agent|agency (cost|problem|perspective)",
 "Liability of foreignness": r"liabilit(y|ies) of foreignness",
 "Uppsala model and psychic distance": r"uppsala|internationali[sz]ation process model|psychic distance",
 "Dynamic capabilities": r"dynamic capabilit",
 "Resource dependence": r"resource dependence",
 "Real options": r"real options?",
 "Eclectic paradigm (OLI)": r"eclectic (paradigm|theory)|\bOLI\b|ownership[- ,]+location[- ,]+(and )?internali",
 "Upper echelons": r"upper echelons?",
 "Signalling theory": r"signal(l)?ing theory",
}
RXT = {k: re.compile(v, re.I) for k, v in THEORIES.items()}
tn = [0] * len(wins); tc = {k: [0] * len(wins) for k in THEORIES}; tany = [0] * len(wins)
for w in IB:
    k = wi(w["year"])
    if k is None or not w["abstract"]: continue
    txt = w["title"] + ". " + w["abstract"]; tn[k] += 1; hit = False
    for name, r in RXT.items():
        if r.search(txt): tc[name][k] += 1; hit = True
    tany[k] += hit
pt = {}
for w in IB:
    if not w["abstract"]: continue
    txt = w["title"] + ". " + w["abstract"]
    hits = [i for i, (name, r) in enumerate(RXT.items()) if r.search(txt)]
    if hits: pt[w["work_id"]] = hits
dump("paper_theories.json", {"names": list(THEORIES), "papers": pt})
dump("theories.json", {"windows": wins, "n": tn, "patterns": THEORIES,
                       "any": [round(a / b, 4) if b >= 50 else None for a, b in zip(tany, tn)],
                       "share": {t: [round(a / b, 4) if b >= 50 else None for a, b in zip(v, tn)] for t, v in tc.items()}})

# ---- map flags
cy = defaultdict(list)
for w in IB:
    cy[w["year"]].append(w["cited_by_count"])
p90 = {y: np.percentile(v, 90) for y, v in cy.items() if len(v) >= 10}
rising = {int(t) for t, d in lc.items() if d["change"] > 0 and d["late"] / max(d["early"], 1e-6) >= 1.5}
ibs = np.array([S[w]["ib"] for w in L]); sms = np.array([S[w]["smj"] for w in L])
qi, qs = np.percentile(ibs, 75), np.percentile(sms, 75)
flags = {}
for w in IB:
    r = L.get(w["work_id"])
    if not r: continue
    s = S[w["work_id"]]
    f = 0
    if w["year"] in p90 and w["cited_by_count"] >= p90[w["year"]]: f |= 1          # high impact for its year
    if w["year"] < 1995 and f & 1: f |= 2                                           # foundational
    if w["year"] >= 2020: f |= 4                                                    # recent
    if r["topic"] in rising: f |= 8                                                 # rising topic
    if s["ib"] >= qi and s["smj"] >= qs: f |= 16                                    # bridge: close to both JIBS and SMJ
    flags[w["work_id"]] = f
dump("flags.json", flags)
print("rising topics:", sorted(labels["topics"][str(t)] for t in rising))
print("bridge papers:", sum(1 for f in flags.values() if f & 16), "high impact:", sum(1 for f in flags.values() if f & 1))
print("CHAPTER DATA DONE")
