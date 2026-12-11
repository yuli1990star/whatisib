"""Profiles that may belong to one person (OpenAlex sometimes splits a scholar): same family name, compatible given
names (Peter J. = Peter Jennings), and a shared institution or a shared co-author. Pairs with two different verified
ORCID iDs, and pairs Yu Li already kept apart, are left out. Writes data/merge_candidates.json for review."""
import json, re, unicodedata, itertools
from collections import defaultdict
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
S = json.load(open(D / "scholar_index.json"))
sep = json.load(open(D / "manual_separate.json"))["groups"] if (D / "manual_separate.json").exists() else []
apart = {frozenset(p) for g in sep for p in itertools.combinations(g, 2)}
PART = {"van", "von", "de", "da", "del", "della", "di", "du", "le", "la", "dos", "das", "der", "den", "ter", "ten", "al", "el"}
fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower()
def split(name):
    t = re.findall(r"[a-z']+", fold(name).replace("-", " "))
    if not t: return [], ""
    k = len(t) - 1
    while k > 0 and t[k - 1] in PART: k -= 1
    return t[:k], " ".join(t[k:])
def compatible(g1, g2):
    if not g1 or not g2: return True
    for a, b in zip(g1, g2):
        if len(a) > 1 and len(b) > 1:
            if a != b: return False
        elif a[0] != b[0]: return False
    return True
by_fam = defaultdict(list)
for s in S:
    g, f = split(s["name"]); s["_g"] = g
    if f: by_fam[f].append(s)
edges = []
for fam, L in by_fam.items():
    for a, b in itertools.combinations(L, 2):
        if frozenset((a["id"], b["id"])) in apart: continue
        if a["orcid"] and b["orcid"] and a["orcid"] != b["orcid"]: continue
        if not compatible(a["_g"], b["_g"]): continue
        si = set(a["insts"]) & set(b["insts"]); sc = set(a["co"]) & set(b["co"])
        if si or sc:
            edges.append((a["id"], b["id"], sorted(si)[:3], len(sc)))
# connected groups
par = {}
def find(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b, *_ in edges: par[find(a)] = find(b)
groups = defaultdict(set)
for a, b, *_ in edges: groups[find(a)] |= {a, b}
ix = {s["id"]: s for s in S}
out = []
for g in groups.values():
    ps = sorted((ix[i] for i in g), key=lambda s: -s["n_ib"])
    ev = [e for e in edges if e[0] in g and e[1] in g]
    out.append({"name": ps[0]["name"], "profiles": [{"id": s["id"], "name": s["name"], "inst": s["inst"] or "", "n": s["n_ib"],
                "years": f'{s["first"]} to {s["last"]}' if s["first"] != s["last"] else str(s["first"]), "orcid": bool(s["orcid"]),
                "titles": s["titles"]} for s in ps],
                "evidence": sorted({i for e in ev for i in e[2]})[:4], "shared_coauthors": max(e[3] for e in ev)})
out.sort(key=lambda g: g["name"].split()[-1])
json.dump(out, open(D / "merge_candidates.json", "w"), ensure_ascii=False, indent=1)
print(len(out), "groups;", sum(len(g["profiles"]) for g in out), "profiles")
