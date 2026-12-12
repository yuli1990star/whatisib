"""Build the static site into build/site from data/ and site_src/.

Interim rule until IB scores exist: an IB paper is a paper in an IB journal.
A paper outside the IB journals also counts as IB when its nearest-neighbour vote
(share of IB-journal papers among its 20 most similar papers from other journals) >= IB_VOTE.
Nothing from data/ that is not meant to be public (abstracts, embeddings) is written out.
"""
import json, shutil, datetime, re, unicodedata
from collections import defaultdict, Counter
from pathlib import Path
import yaml, pycountry
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
D, SRC, OUT = ROOT / "data", ROOT / "site_src", ROOT / "build" / "site"
IB_GROUPS = {"ib_anchor", "ib_corpus"}
IB_VOTE = 0.5
MIN_IB_PAPERS = 1
ACTIVE_SINCE = 2016

cfg = yaml.safe_load(open(ROOT / "config" / "journals.yaml"))
ROLE = {"ib_anchor": "IB anchor", "ib_corpus": "IB journal", "strategy_anchor": "Strategy anchor",
        "reference_anchors": "Discipline reference", "comparison": "Comparison"}
journals = {}
for g in ROLE:
    for j in cfg[g]:
        journals[j["abbrev"]] = {"name": j["name"], "group": g,
                                 "role": ROLE[g] + (f" ({j['discipline']})" if j.get("discipline") else "")}
S = cfg["settings"]

def country_name(code):
    try:
        return pycountry.countries.get(alpha_2=code).name if code else None
    except Exception:
        return None

import re as _re, sys as _sys0
_sys0.path.insert(0, str(Path(__file__).resolve().parent))
from ibdef import is_ib as _is_ib
slug = lambda x: _re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")

# ---- papers
scores = {}
EXCLUDE = set(json.load(open(D / "exclude_ids.json"))) if (D / "exclude_ids.json").exists() else set()
if (D / "scores.jsonl").exists():
    for l in open(D / "scores.jsonl"):
        r = json.loads(l); scores[r["work_id"]] = r

_BAD_INST = _re.compile(r"system|ministry|government|council|foundation|national bureau", _re.I)
def raw_inst(raw):
    """No institution matched by OpenAlex: take the name from the affiliation text printed on the paper,
    preferring the part that names a university or school, and leaving out departments, streets and e-mail."""
    if not raw: return None
    raw = _re.sub(r"\(e-?mail[^)]*\)|\S+@\S+", "", raw, flags=_re.I)
    segs = [s.strip(" .;") for s in _re.split(r"[,;]", raw) if s.strip(" .;")]
    segs = [s for s in segs if not _re.search(r"\d", s) and len(s) > 2]
    if not segs: return None
    key = _re.compile(r"universit|school|college|institut|ecole|école|hochschule|academy|polytechnic|business school|HEC|INSEAD|bank|fund|centre|center", _re.I)
    dep = _re.compile(r"^(department|dept|faculty|division|graduate school of|school of (?!business|management|economics))", _re.I)
    pick = [s for s in segs if key.search(s) and not dep.search(s)] or [s for s in segs if not dep.search(s)] or segs
    s = pick[0]
    return s if len(s) <= 90 else None
def printed_inst(insts, raw):
    """The institution as printed on the paper: OpenAlex can attach every affiliation a person has ever had to a
    paper, so prefer the institutions whose names appear in the paper's own affiliation text."""
    names = [i["name"] for i in insts if i.get("name")]
    if not names: return raw_inst(raw)
    r = (raw or "").lower()
    named = [n for n in names if n.lower() in r] if r else []
    for pool in (named, names):
        good = [n for n in pool if not _BAD_INST.search(n)]
        if good: return good[0]
    return names[0]
# ---- citation-style labels: one to three authors are all listed (APA style); four or more become "et al."
def _surname(n): t = (n or "").split(); return t[-1] if t else ""
def cite_names(names, n_total):
    s = [_surname(x) for x in names if x]
    if n_total >= 4 or not s: return f"{s[0]} et al." if s else ""
    if len(s) == 1: return s[0]
    if len(s) == 2: return f"{s[0]} and {s[1]}"
    return f"{s[0]}, {s[1]}, and {s[2]}"
def cite_label(p, paren=True):
    n = len(p.get("names") or []) + (10 if p.get("more") else 0)
    a = cite_names(p.get("names") or [], n)
    return f"{a} ({p['year']})" if paren else f"{a} {p['year']}"
# names OpenAlex prints family name first, put back in the order the publisher deposited (see 07f)
_name_fix = {}
if (D / "crossref_names.json").exists():
    import unicodedata as _udx
    _nx = lambda n: " ".join(_udx.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower().replace("-", " ").replace(".", " ").split())
    _oa_names = {json.loads(l)["author_id"]: json.loads(l)["name"] for l in open(D / "authors.jsonl")}
    for _a, _nm in json.load(open(D / "crossref_names.json")).items():
        _o = _oa_names.get(_a, "")
        if _nx(_o).split() != _nx(_nm).split() and sorted(_nx(_o).split()) == sorted(_nx(_nm).split()):
            _bn = {_nx(t): t for t in _o.split()}
            _name_fix[_a] = " ".join(_bn.get(t, t) for t in _nx(_nm).split())
# names OpenAlex prints in another script (Cyrillic, Greek, Chinese, Japanese): the publisher's Latin spelling (see 07g)
_latin = json.load(open(D / "latin_names.json")) if (D / "latin_names.json").exists() else {}
_name_fix.update(_latin)
import unicodedata as _ucd
_NOTPERSON = _re.compile(r"\b(verlag|publishing|publishers|press|gmbh|ltd|inc|editorial board|anonymous)\b", _re.I)   # publishers listed as authors
_nonlat = lambda s: sum(1 for ch in s or "" if ch.isalpha() and not _ucd.name(ch, "").startswith("LATIN"))
_HMERGE = {i: g["ids"][0] for g in (json.load(open(D / "manual_merge_people.json")) if (D / "manual_merge_people.json").exists() else []) for i in g["ids"][1:]}
papers, allp, by_author, authorship = {}, {}, defaultdict(list), {}
merge = json.load(open(D / "author_merge.json"))
# ---- keep a merge of two OpenAlex profiles only when the papers support it:
# compatible printed names, and a shared institution, two shared co-authors, or one ORCID record listing papers of both
import unicodedata as _ud1
_n1 = lambda n: " ".join(_ud1.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower().replace("-", " ").replace(".", " ").split())
_orcid_oa = {json.loads(l)["author_id"]: json.loads(l).get("orcid") for l in open(D / "author_checks.jsonl")}
_ow = {}
if (D / "orcid_works.jsonl").exists():
    for l in open(D / "orcid_works.jsonl"):
        r = json.loads(l); _ow[r["orcid"]] = (set(r["dois"]), set(r["titles"]))
_pi, _pc, _pn, _pw, _aorc = defaultdict(set), defaultdict(Counter), defaultdict(set), defaultdict(set), {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l); nm = [_n1(a["name"]) for a in w["authors"]]
    for k, a in enumerate(w["authors"]):
        x = a.get("author_id")
        if not x: continue
        _pi[x] |= {i["name"] for i in a.get("institutions") or [] if i.get("name")}
        for c in set(nm) - {nm[k]}: _pc[x][c] += 1
        if a.get("orcid"): _aorc[x] = a["orcid"].rsplit("/", 1)[-1]
        _pn[x].add(nm[k]); _pw[x].add(((w.get("doi") or "").lower().replace("https://doi.org/", ""), (w["title"] or "").lower().strip()))
def _compat(a, b):
    """Printed names that can belong to one person: same surname and first initial; or the same tokens in another
    order (Chen Qi, Qi Chen); or a shorter name contained in a longer one (Revti Raman, Revti Raman Sharma); or the
    same first name plus another shared name (Amanda L. Woods, Amanda Woods Herron); a single token equal to the surname."""
    x, y = a.split(), b.split()
    if not (x and y): return False
    if x[-1] == y[-1] and (len(x) == 1 or len(y) == 1 or x[0][0] == y[0][0]): return True
    sx, sy = set(x), set(y)
    if sx == sy or sx <= sy or sy <= sx: return True
    if sorted("".join(x)) == sorted("".join(y)): return True          # Zhang Xiao-jun, Xiaojun Zhang
    if x[-1] == y[-1] and {t for t in x[:-1] if len(t) > 1} & set(y[:-1]): return True
    return x[0] == y[0] and len({t for t in sx & sy if len(t) > 1}) >= 2
def _orcid_lists(o, x):
    return o in _ow and any(d in _ow[o][0] or t in _ow[o][1] for d, t in _pw[x])
_groups = defaultdict(set)
for s, t in merge.items(): _groups[t].add(s)
dropped = []
_unmerge = set(json.load(open(D / "manual_unmerge.json"))) if (D / "manual_unmerge.json").exists() else set()
for s, t in list(merge.items()):
    others = ({t} | _groups[t]) - {s}
    if s in _unmerge or not any(_compat(x, y) for x in _pn[s] for y in set().union(*(_pn[o] for o in others))):
        dropped.append(s); del merge[s]
print("profile merges kept:", len(merge), "; dropped because the printed names do not match:", len(dropped))
json.dump([[s, sorted(_pn[s])] for s in dropped], open(D / "merges_dropped.json", "w"), ensure_ascii=False)
# ---- authorships OpenAlex left without a person: attach them by the paper itself
# (same name, and a co-author or an institution shared with that person's other papers; only if one person fits)
import unicodedata as _ud0
_n0 = lambda n: " ".join(_ud0.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower().replace("-", " ").replace(".", " ").split())
_ids_of_name, _inst_of, _co_of = defaultdict(set), defaultdict(set), defaultdict(set)
_corpus = [json.loads(l) for l in open(D / "corpus.jsonl")]
for w in _corpus:
    nm = [_n0(a["name"]) for a in w["authors"]]
    for k, a in enumerate(w["authors"]):
        aid = merge.get(a.get("author_id"), a.get("author_id"))
        if not aid: continue
        _ids_of_name[nm[k]].add(aid)
        _inst_of[aid] |= {i["name"] for i in a.get("institutions") or [] if i.get("name")}
        _co_of[aid] |= set(nm) - {nm[k]}
filled = {}
for w in _corpus:
    nm = [_n0(a["name"]) for a in w["authors"]]
    for k, a in enumerate(w["authors"]):
        if a.get("author_id"): continue
        insts = {i["name"] for i in a.get("institutions") or [] if i.get("name")}
        co = set(nm) - {nm[k]}
        fit = [x for x in _ids_of_name.get(nm[k], ()) if (insts & _inst_of[x]) or (co & _co_of[x])]
        if len(fit) == 1:
            filled[(w["work_id"], k)] = fit[0]
print("authorships without an OpenAlex person, attached by name plus shared co-author or institution:", len(filled))
# authorships OpenAlex has not yet linked to any person (mostly very recent papers): link by ORCID to a known person,
# otherwise give them a person of their own, one per name and institution
import hashlib as _hl
_by_orcid = {}
for l in open(D / "authors.jsonl"):
    r = json.loads(l)
    if r.get("orcid"): _by_orcid.setdefault(r["orcid"].rsplit("/", 1)[-1], merge.get(r["author_id"], r["author_id"]))
SYN = {}
# a known person with exactly the same name and the same institution on some paper is the same person
_ni = defaultdict(set)
for w in _corpus:
    for a in w["authors"]:
        if a.get("author_id"):
            for i in a.get("institutions") or []:
                if i.get("name"): _ni[(_n0(a["name"]), i["name"])].add(merge.get(a["author_id"], a["author_id"]))
_nauth = Counter(merge.get(a["author_id"], a["author_id"]) for w in _corpus for a in w["authors"] if a.get("author_id"))
_zni = {}
for w in _corpus:
    for k, a in enumerate(w["authors"]):
        if a.get("author_id") or (w["work_id"], k) in filled: continue
        o = (a.get("orcid") or "").rsplit("/", 1)[-1]
        insts = [i["name"] for i in a.get("institutions") or [] if i.get("name")]
        inst = insts[0] if insts else ""
        key = _n0(a["name"]) + "|" + inst
        if o and o in _by_orcid: filled[(w["work_id"], k)] = _by_orcid[o]; continue
        if inst and key in _zni: filled[(w["work_id"], k)] = _zni[key]; continue
        # same name and same institution as someone OpenAlex knows: that person (the one with most papers if several)
        cands = set().union(*[_ni.get((_n0(a["name"]), i), set()) for i in insts] or [set()])
        if cands:
            filled[(w["work_id"], k)] = max(sorted(cands), key=lambda c: _nauth[c]); continue
        sid = "Z" + _hl.md5((o or key).encode()).hexdigest()[:10]
        if o: _by_orcid[o] = sid
        if inst: _zni[key] = sid
        filled[(w["work_id"], k)] = sid
        SYN.setdefault(sid, {"author_id": sid, "name": a["name"], "orcid": ("https://orcid.org/" + o) if o else None})
print("authorships given a person by ORCID or by name and institution:", sum(1 for v in filled.values() if v.startswith("Z")), "new people:", len(SYN))
# ---- names as printed on the papers (OpenAlex raw_author_name, data/bylines.json from 07i_bylines.py)
_BYLINES = json.load(open(D / "bylines.json")) if (D / "bylines.json").exists() else {}
_BYL = defaultdict(list)          # author id -> [(year, name as printed)]
_MANUAL_NAMES = json.load(open(D / "manual_names.json")) if (D / "manual_names.json").exists() else {}   # names fixed by hand
def _latin_ok(s):
    return all(not ch.isalpha() or unicodedata.name(ch, "").startswith("LATIN") for ch in s)
def _clean_byline(s):
    s = " ".join((s or "").replace("\u00a0", " ").split()).strip(" ,;*")
    if not s: return ""
    if "," in s:                                   # "Buckley, Peter J." -> "Peter J. Buckley"
        fam, _, giv = s.partition(","); s = (giv.strip() + " " + fam.strip()).strip()
    if s.isupper() or s.islower():                 # "PETER J. BUCKLEY" -> "Peter J. Buckley"
        s = " ".join(t[:1].upper() + t[1:].lower() if len(t) > 2 else t.upper() for t in s.split())
    # single initials get a full stop, and run-together initials are spaced: "Peter J Buckley", "P.J. Buckley"
    out = []
    _tk = s.split()
    for j, t in enumerate(_tk):
        if j < len(_tk) - 1 and re.fullmatch(r"[A-Z]{2,3}", t) and t not in ("II", "III", "IV"):   # "TL Hill" -> "T. L. Hill"
            out += [c + "." for c in t]; continue
        if re.fullmatch(r"(?:[A-Z]\.)+[A-Z]", t): t = t + "."                  # "C.P" -> "C.P."
        m = re.fullmatch(r"((?:[A-Z]\.)+)([A-Z][a-z'\u00C0-\u024F-]+)", t)
        if m: out += [x + "." for x in m.group(1).split(".") if x] + [m.group(2)]
        elif re.fullmatch(r"(?:[A-Z]\.){2,}", t): out += [x + "." for x in t.split(".") if x]
        elif re.fullmatch(r"[A-Z]", t): out.append(t + ".")
        else: out.append(t)
    return " ".join(out)
def _fold_name(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower().replace("-", " ")
def _same_person(byline, name):
    """The printed name and the profile name share the family name (any word of four or more letters in common,
    or the last word), so a misplaced byline cannot rename someone."""
    a = re.findall(r"[a-z']+", _fold_name(byline)); b = re.findall(r"[a-z']+", _fold_name(name))
    if not a or not b: return False
    return a[-1] in b or b[-1] in a or bool({x for x in a if len(x) >= 4} & {x for x in b if len(x) >= 4})
_ROMAN = {"II", "III", "IV", "Jr.", "Sr.", "Jr", "Sr"}
def _clean_ok(f):
    """A printed name we can show as it is: two to five words, no word in capitals, no stray lower-case words."""
    t = f.split()
    if not 2 <= len(t) <= 5 or "," in f: return False
    for x in t:
        if x in _ROMAN: continue
        if len(x) >= 3 and sum(c.isupper() for c in x) >= 3: return False
        if x[0].islower() and x.lower() not in _PART_N: return False
    return True
_PART_N = {"van", "von", "de", "da", "del", "della", "di", "du", "le", "la", "dos", "das", "der", "den", "ter", "ten", "al", "el", "e", "y"}
def byline_name(aid, oa_name):
    """The way the scholar signs papers: the most frequent printed form, preferring forms that spell out a given name;
    ties go to the most recent paper."""
    forms = Counter(); last = {}
    for y, raw in _BYL.get(aid, []):
        if not _latin_ok(raw) or not _same_person(raw, oa_name): continue
        f = _clean_byline(raw)
        if not _clean_ok(f): continue
        forms[f] += 1; last[f] = max(last.get(f, 0), y)
    if not forms: return None
    # prefer forms with at least one given name written out ("S. Tamer Cavusgil" over "S. T. Cavusgil")
    full = {f: n for f, n in forms.items() if any(not re.fullmatch(r"[A-Z]\.", x) for x in f.split()[:-1])}
    pool = full or forms
    return max(pool, key=lambda f: (pool[f], last[f]))
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in EXCLUDE:
        continue
    sc = scores.get(w["work_id"])
    is_ib = _is_ib(w, sc)
    # OpenAlex sometimes lists one author twice, once in Latin letters and once in another script, and a native-script
    # name with no Latin spelling on record is such a duplicate (for example 謝劍平 beside Joseph C. P. Shieh): drop it
    _keep = [k for k, a in enumerate(w["authors"]) if not (_nonlat(a["name"]) > 1 and a.get("author_id") not in _latin)
             and not _NOTPERSON.search(a["name"])]
    _fill = {(w["work_id"], j): filled[(w["work_id"], k)] for j, k in enumerate(_keep) if (w["work_id"], k) in filled}
    _blo = _BYLINES.get(w["work_id"]) or []
    _blk = [_blo[k] for k in _keep] if len(_blo) == len(w["authors"]) else []
    w = dict(w, authors=[w["authors"][k] for k in _keep])
    _blp = _blk
    names = [(_cb if k < len(_blp) and _blp[k] and _latin_ok(_blp[k]) and _same_person(_blp[k], a["name"]) and _clean_ok(_cb := _clean_byline(_blp[k])) else None) or _name_fix.get(a.get("author_id"), a["name"])
             for k, a in enumerate(w["authors"])]
    rec = {"title": w["title"], "doi": w["doi"], "year": w["year"], "journal": w["journal"],
           "authors": ", ".join(names[:6]) + (" et al." if len(names) > 6 else ""),
           "ib": is_ib, "has_abs": bool(w["abstract"]), "id": w["work_id"], "names": names[:6], "more": len(names) > 6}
    allp[w["work_id"]] = rec
    if is_ib:
        papers[w["work_id"]] = rec          # charts, map and themes use IB papers only
    seen = set()
    ids_here = [merge.get(a.get("author_id"), a.get("author_id")) or _fill.get((w["work_id"], k)) for k, a in enumerate(w["authors"])]
    ids_here = [_HMERGE.get(x, x) for x in ids_here]
    rec["aids"] = ids_here[:6]
    _bl = _blk
    for k, a in enumerate(w["authors"]):
        aid = ids_here[k]
        if aid and k < len(_bl) and _bl[k]: _BYL[aid].append((w["year"], _bl[k]))
        if aid and aid not in seen:
            seen.add(aid); by_author[aid].append(w["work_id"])
            insts = a.get("institutions") or []
            authorship[(w["work_id"], aid)] = ({i["name"] for i in insts if i.get("name")},
                                              {i["country"] for i in insts if i.get("country")},
                                              {x for x in ids_here if x and x != aid},
                                              printed_inst(insts, a.get("raw_affiliation")))

authors_name = {json.loads(l)["author_id"]: json.loads(l)["name"] for l in open(D / "authors.jsonl")}
# ---- split OpenAlex profiles that hold several people
# Papers of one profile are linked when they share an institution or a co-author; linked groups that share a
# country are joined (people move within a country). Groups left with no country in common are different people.
def split_profile(aid, wids):
    info = {w: authorship.get((w, aid), (set(), set(), set(), None)) for w in wids}
    parent = {w: w for w in wids}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b): parent[find(a)] = find(b)
    for i, a in enumerate(wids):
        for b in wids[i + 1:]:
            if info[a][0] & info[b][0] or info[a][2] & info[b][2]:
                union(a, b)
    comps = defaultdict(list)
    for w in wids: comps[find(w)].append(w)
    groups = [c for c in comps.values() if any(info[w][1] for w in c)]
    bare = [w for c in comps.values() if not any(info[x][1] for x in c) for w in c]
    joined = True
    while joined:                                   # join groups that share a country
        joined = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                ci = set().union(*(info[w][1] for w in groups[i])); cj = set().union(*(info[w][1] for w in groups[j]))
                if ci & cj:
                    groups[i] += groups.pop(j); joined = True; break
            if joined: break
    if not groups:
        return [wids]
    groups.sort(key=lambda g: -len(g))
    groups[0] += bare                               # papers with no affiliation stay with the largest group
    return groups
import unicodedata as _ud
_nn = lambda n: " ".join(_ud.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower().replace("-", " ").split())
ids_by_name = defaultdict(set)
for l in open(D / "corpus.jsonl"):
    for a in json.loads(l)["authors"]:
        if a.get("author_id"): ids_by_name[_nn(a["name"])].add(a["author_id"])
conflated = {json.loads(l)["author_id"] for l in open(D / "author_checks.jsonl") if json.loads(l).get("oa_conflated")}
split_ids, split_inst = {}, {}
# an ORCID record is the authority: papers listed in the holder's ORCID works stay together under the main profile
_orcid_of = {json.loads(l)["author_id"]: json.loads(l).get("orcid") for l in open(D / "author_checks.jsonl")}
orcid_works = {}
if (D / "orcid_works.jsonl").exists():
    for l in open(D / "orcid_works.jsonl"):
        r = json.loads(l); orcid_works[r["orcid"]] = (set(r["dois"]), set(r["titles"]))
_doi = lambda w: (allp[w].get("doi") or "").lower().replace("https://doi.org/", "")
def in_orcid(w, ow):
    return _doi(w) in ow[0] or (allp[w]["title"] or "").lower().strip() in ow[1]
keep_whole = json.load(open(D / "manual_keep_whole.json")) if (D / "manual_keep_whole.json").exists() else {}
keep_whole.update({i: "merged by hand after review" for i in set(_HMERGE.values())})
split_candidates, orcid_kept, orcid_wrong = set(), 0, set()
for aid in list(by_author):
    wids = by_author[aid]
    if len(wids) < 2: continue
    # only profiles at risk of holding several people: a name shared by 3+ OpenAlex ids, or a conflated profile
    if aid not in conflated and len(ids_by_name[_nn(authors_name.get(aid, ""))]) < 3: continue
    gs = split_profile(aid, wids)
    if len(gs) < 2: continue
    split_candidates.add(aid)
    o = _orcid_of.get(aid)
    if o and o in orcid_works:
        ow = orcid_works[o]
        if not (ow[0] or ow[1]):
            if aid not in conflated:
                gs = [wids]                            # ORCID with no works listed: trust the ORCID, keep one person
        else:
            own = [g for g in gs if any(in_orcid(w, ow) for w in g)]
            rest = [g for g in gs if g not in own]
            if own:
                gs = [sum(own, [])] + sorted(rest, key=lambda g: -len(g))
            else:
                orcid_wrong.add(aid)                   # the ORCID record lists none of these papers: it is someone else's
        if len(gs) == 1: orcid_kept += 1
    if aid in keep_whole:
        gs = [wids]
    if len(gs) == 1 and aid in orcid_wrong:
        latest = max(wids, key=lambda w: allp[w]["year"])
        split_inst[aid] = (authorship.get((latest, aid), (None, None, None, None))[3], allp[latest]["year"])
    if len(gs) > 1:
        owner_first = bool(o and o in orcid_works and any(in_orcid(w, orcid_works[o]) for w in gs[0]))
        for k, g in enumerate(gs):
            nid = aid if k == 0 else f"{aid}-{k + 1}"
            by_author[nid] = g
            if k == 0 and owner_first:
                continue                                # the ORCID holder keeps the profile's own affiliation
            latest = max(g, key=lambda w: allp[w]["year"])
            split_inst[nid] = (authorship.get((latest, aid), (None, None, None, None))[3], allp[latest]["year"])
            split_ids[nid] = aid
print("profiles split into several people:", len({v for v in split_ids.values()}), "; kept whole by ORCID:", orcid_kept)
json.dump(sorted(split_candidates), open(D / "split_profiles.json", "w"))

_corr = json.load(open(D / "manual_affiliations.json")) if (D / "manual_affiliations.json").exists() else {}
# profiles of one person, merged by hand after review (with the person's current institution where known)
for _g in (json.load(open(D / "manual_merge_people.json")) if (D / "manual_merge_people.json").exists() else []):
    if _g.get("inst"): _corr[_g["ids"][0]] = {"inst": _g["inst"], "year": 2026, "source": _g["source"]}
_orc_emp = {}
for l in open(D / "orcid_cache.jsonl"):
    r = json.loads(l); _orc_emp[r["orcid"]] = r.get("employments") or []
def verified_orcid(aid):
    """The ORCID OpenAlex attached, only if the ORCID record itself lists at least one of these papers."""
    o = (authors.get(split_ids.get(aid, aid), {}).get("orcid") or "").rsplit("/", 1)[-1]
    if not o or o not in _ow or aid in orcid_wrong: return None
    for w in by_author[aid]:
        d = (allp[w].get("doi") or "").lower().replace("https://doi.org/", ""); t = (allp[w]["title"] or "").lower().strip()
        if (d and d in _ow[o][0]) or t in _ow[o][1]: return o
    return None
def latest_affiliation_paper(aid):
    """Affiliation as printed on the person's most recent paper in the 21 journals (first institution listed).
    Within the latest year with any affiliation, the institution named on most of that year's papers wins."""
    by_year = defaultdict(Counter)
    for w in by_author[aid]:
        inst = authorship.get((w, aid), (None, None, None, None))[3]
        if inst: by_year[allp[w]["year"]][inst] += 1
    if not by_year: return {}
    y = max(by_year)
    return {"display_inst": by_year[y].most_common(1)[0][0], "display_year": y, "display_source": "paper"}
def latest_affiliation(aid):
    """Papers first. A verified ORCID record overrides only when it names a current employer that started after
    the latest paper (people who moved recently)."""
    if aid in _corr:
        return {"display_inst": _corr[aid]["inst"], "display_year": _corr[aid]["year"], "display_source": "correction"}
    c = latest_affiliation_paper(aid)
    o = verified_orcid(aid)
    if o:
        cur = [e for e in _orc_emp.get(o, []) if not e.get("end") and e.get("start")]
        if cur:
            e = max(cur, key=lambda e: e["start"])
            if e["start"] > (c.get("display_year") or 0):
                return {"display_inst": e["org"], "display_year": e["start"], "display_source": "orcid"}
    return c
_orc_name = {}
if (D / "orcid_names.jsonl").exists():
    for l in open(D / "orcid_names.jsonl"):
        r = json.loads(l); _orc_name[r["orcid"]] = (r["given"] or "").strip() + " " + (r["family"] or "").strip()
_cr_names = {}
if (D / "crossref_names.json").exists():
    _cr_names = json.load(open(D / "crossref_names.json"))
_reorder_candidates = {}
def display_name(aid, oa_name):
    """OpenAlex sometimes prints a name family name first ('Li Yu' for Yu Li). When the scholar's verified ORCID
    record gives the same words in another order, the publisher's own record of one of their papers (Crossref)
    decides the order. Spelling, accents and capitals stay as OpenAlex has them."""
    if aid in _MANUAL_NAMES: return _MANUAL_NAMES[aid]
    _bn = byline_name(aid, oa_name)
    if _bn: return _bn
    if aid in _latin: return _latin[aid]
    # names printed family name first with initials last ("Geraghty James A.") become "James A. Geraghty"
    _t = oa_name.split()
    if len(_t) >= 3 and _re.fullmatch(r"[A-Z]\.?", _t[-1]) and not _re.fullmatch(r"[A-Z]\.?", _t[0]): return " ".join(_t[1:] + _t[:1])
    if split_ids.get(aid) in _latin: return _latin[split_ids[aid]]
    o = verified_orcid(aid)
    on = _orc_name.get(o, "").strip() if o else ""
    toks = oa_name.split()
    if not on or sorted(_n1(on).split()) != sorted(_n1(oa_name).split()) or _n1(on).split() == _n1(oa_name).split():
        return oa_name
    w = next((x for x in by_author[aid] if allp[x].get("doi")), None)
    if w: _reorder_candidates[aid] = (allp[w]["doi"], oa_name)
    cr = _cr_names.get(aid)
    if not cr or sorted(_n1(cr).split()) != sorted(_n1(oa_name).split()): return oa_name
    by_norm = {_n1(t): t for t in toks}
    return " ".join(by_norm.get(t, t) for t in _n1(cr).split())
split_ids_base_ok = lambda aid: aid not in orcid_wrong
# ---- scholars: listed with >= 1 IB paper; their other papers in the 21 journals are shown too
checks = {json.loads(l)["author_id"]: json.loads(l) for l in open(D / "author_checks.jsonl")}
authors = {json.loads(l)["author_id"]: json.loads(l) for l in open(D / "authors.jsonl")}
authors.update(SYN)
topic_of = {}
if (D / "map_layout.jsonl").exists():
    for l in open(D / "map_layout.jsonl"):
        r = json.loads(l); topic_of[r["work_id"]] = r["topic"]
_lab = json.load(open(D / "topic_labels.json"))["topics"] if (D / "topic_labels.json").exists() else {}
scholars = []
for aid, wids in by_author.items():
    ps = sorted((allp[w] for w in wids), key=lambda p: (-p["year"], p["title"] or ""))
    ib_ps = [p for p in ps if p["ib"]]
    n_ib = len(ib_ps)
    if n_ib < MIN_IB_PAPERS:
        continue
    base = split_ids.get(aid, aid)
    a = authors[base]
    c = latest_affiliation(aid)
    if c.get("display_inst"): c = dict(c, display_inst=_re.sub(r"\s*\((e-?mail|email)[^)]*\)", "", c["display_inst"]).strip())
    tcount = Counter(topic_of[p["id"]] for p in ib_ps if p["id"] in topic_of)
    other_j = Counter(p["journal"] for p in ps if not p["ib"])
    scholars.append({
        "id": aid, "name": display_name(aid, a["name"]), "orcid": ("https://orcid.org/" + verified_orcid(aid)) if verified_orcid(aid) else None, "split": aid in split_ids,
        "inst": c.get("display_inst"), "country": None,
        "inst_year": c.get("display_year"), "inst_src": c.get("display_source"),
        "n_ib": n_ib, "n_papers": len(ps), "ib_share": round(n_ib / len(ps), 2),
        "first_year": min(p["year"] for p in ps), "last_year": max(p["year"] for p in ps),
        "topics": [[_lab.get(str(t), ""), slug(_lab.get(str(t), "")), n] for t, n in tcount.most_common(4)],
        "other_journals": ", ".join(f"{j} ({n})" for j, n in other_j.most_common()),
        "papers": [dict(p, journal=journals[p["journal"]]["name"], jcode=p["journal"]) for p in ib_ps],
        "other_papers": [dict(p, journal=journals[p["journal"]]["name"]) for p in ps if not p["ib"]],
    })
# family name first for sorting; particles such as "van" or "de" stay with the family name
_PART = {"van", "von", "de", "da", "del", "della", "di", "du", "le", "la", "dos", "das", "der", "den", "ter", "ten", "al", "el"}
def _sortkey(name):
    t = [x for x in name.replace(",", " ").split() if x]
    if not t: return ""
    k = len(t) - 1
    while k > 0 and t[k - 1].lower() in _PART: k -= 1
    return _n1(" ".join(t[k:])) + ", " + _n1(" ".join(t[:k]))
# for review: people created here (no OpenAlex id) who share a name with someone already in the directory
_dn = defaultdict(list)
for s in scholars: _dn[_n0(s["name"])].append(s)
_rev = []
for s in scholars:
    if s["id"].startswith("Z"):
        others = [o for o in _dn[_n0(s["name"])] if o["id"] != s["id"]]
        if others: _rev.append({"new": [s["id"], s["name"], s["inst"], [p["title"] for p in s["papers"]][:2]],
                                "existing": [[o["id"], o["name"], o["inst"], o["n_ib"]] for o in others]})
json.dump(_rev, open(D / "new_people_review.json", "w"), ensure_ascii=False, indent=1)
# for review: everything needed to spot one person split across several profiles
_sinst = defaultdict(set)
for (wid, aid), v in authorship.items():
    if v[3]: _sinst[aid].add(v[3])
json.dump([{"id": s["id"], "name": s["name"], "orcid": s["orcid"], "n_ib": s["n_ib"], "first": s["first_year"], "last": s["last_year"],
            "inst": s["inst"], "insts": sorted(_sinst.get(s["id"], ())), "papers": [p["id"] for p in s["papers"] + s["other_papers"]],
            "co": sorted({a for p in s["papers"] + s["other_papers"] for a in (p.get("aids") or []) if a and a != s["id"]}),
            "titles": [[p["title"], p["year"], p["jcode"]] for p in s["papers"][:3]]} for s in scholars],
          open(D / "scholar_index.json", "w"), ensure_ascii=False)
print("new people sharing a name with someone in the directory:", len(_rev))
SJ = [j for j in journals if journals[j]["group"] in IB_GROUPS] + sorted((j for j in journals if journals[j]["group"] not in IB_GROUPS), key=lambda j: journals[j]["name"])
for s in scholars: s["sortkey"] = _sortkey(s["name"])
scholars.sort(key=lambda s: (-s["n_ib"], s["name"]))
# ---- author names under paper titles link to scholar pages (split profiles resolved per paper)
DIRSET = {s["id"] for s in scholars}
_owner = {(w, base): nid for nid, base in split_ids.items() for w in by_author[nid]}
from markupsafe import Markup, escape as _esc
def author_links(p):
    out = []
    for nm, aid in zip(p.get("names") or [], p.get("aids") or []):
        sid = _owner.get((p["id"], aid), aid) if aid else None
        out.append(f'<a href="/scholars/{sid}/">{_esc(nm)}</a>' if sid in DIRSET else str(_esc(nm)))
    return Markup(", ".join(out) + (" et al." if p.get("more") else ""))
_winst = defaultdict(set)          # institutions printed on each paper, for the map search
for (_wid, _aid), _v in authorship.items():
    if _v[3]: _winst[_wid].add(_v[3])
def author_pairs(p):
    res = []
    for nm, aid in zip(p.get("names") or [], p.get("aids") or []):
        sid = _owner.get((p["id"], aid), aid) if aid else None
        res.append([nm, sid if sid in DIRSET else ""])
    return res

# ---- coverage table
decades = list(range(1970, 2030, 10))
cov = defaultdict(lambda: [[0, 0] for _ in decades])
for p in papers.values():
    cell = cov[p["journal"]][(p["year"] - 1970) // 10]
    cell[0] += 1; cell[1] += p["has_abs"]
order = list(journals)
coverage = [{"j": j, "cells": [round(100 * b / a) if a >= 10 else None for a, b in cov[j]]} for j in order
            if j in cov and journals[j]["group"] in IB_GROUPS]
jt = []
for j in order:
    if j in cov:
        n = sum(a for a, _ in cov[j]); k = sum(b for _, b in cov[j])
        jt.append({"name": journals[j]["name"], "role": journals[j]["role"], "n": f"{n:,}", "pct": f"{round(100 * k / n)}%" if journals[j]["group"] in IB_GROUPS else "",
                   "how": "All papers" if journals[j]["group"] in IB_GROUPS else "Neighbour vote"})

# ---- map export (only when the layout exists)
REGION_PALETTE = ["#2F6DB5", "#D9822B", "#169C83", "#C9A100", "#C85A8E", "#4F8A2E", "#6B5BC4", "#C2453D"]
layout_f = D / "map_layout.jsonl"
map_files = None
n_map = 0
if layout_f.exists():
    import numpy as np
    L = [r for r in (json.loads(l) for l in open(layout_f)) if r["work_id"] in papers]
    n_map = len(L)
    sc_all = {}
    for l in open(D / "scores.jsonl"):
        r = json.loads(l); sc_all[r["work_id"]] = r
    labels = json.load(open(D / "topic_labels.json")) if (D / "topic_labels.json").exists() else {}
    xs = np.array([r["x"] for r in L]); ys = np.array([r["y"] for r in L])
    span = max(xs.max() - xs.min(), ys.max() - ys.min())
    qx = ((xs - xs.min()) / span * 65535).astype(int); qy = ((ys - ys.min()) / span * 65535).astype(int)
    qx += (65535 - qx.max()) // 2; qy += (65535 - qy.max()) // 2
    pull = np.array([sc_all[r["work_id"]]["smj"] - sc_all[r["work_id"]]["ib"] for r in L])
    pull = np.clip(pull / np.percentile(np.abs(pull), 95) * 100, -100, 100).round().astype(int)
    jlist = [j for j in journals if j in cov]
    jidx = {j: k for k, j in enumerate(jlist)}
    n_t = max(r["topic"] for r in L) + 1; n_r = max(r["region"] for r in L) + 1
    reg_colour = labels.get("region_colours") or [REGION_PALETTE[k % len(REGION_PALETTE)] for k in range(n_r)]
    t_reg = {r["topic"]: r["region"] for r in L}
    def centre(sel):
        return float(np.median(qx[sel])), float(np.median(qy[sel]))
    tarr = np.array([r["topic"] for r in L]); rarr = np.array([r["region"] for r in L])
    topics_out = []
    for t in range(n_t):
        cx, cy = centre(tarr == t)
        lab_t = (labels.get("topics") or {}).get(str(t), f"Topic {t + 1}")
        topics_out.append({"label": lab_t, "slug": slug(lab_t), "cx": cx, "cy": cy,
                           "colour": reg_colour[t_reg[t]], "region": t_reg[t]})
    regions_out = []
    for k in range(n_r):
        cx, cy = centre(rarr == k)
        regions_out.append({"label": (labels.get("regions") or {}).get(str(k), f"Region {k + 1}"), "cx": cx, "cy": cy,
                            "n": int((rarr == k).sum()), "k": k})
    W = [papers[r["work_id"]] for r in L]
    FL = json.load(open(D / "site" / "flags.json")) if (D / "site" / "flags.json").exists() else {}
    # citations among the mapped papers, as offsets plus targets (each paper's references that are on the map)
    _mi = {r["work_id"]: k for k, r in enumerate(L)}
    _refs = {}
    for l in open(D / "corpus.jsonl"):
        w = json.loads(l)
        if w["work_id"] in _mi: _refs[_mi[w["work_id"]]] = sorted({_mi[x] for x in (w["referenced_works"] or []) if x in _mi and _mi[x] != _mi[w["work_id"]]})
    # reference nodes: books, chapters and papers outside the map that at least 20 mapped IB papers cite
    # (placed at the average position of the papers that cite them)
    _ext_meta = {}
    if (D / "external_refs.jsonl").exists():
        for l in open(D / "external_refs.jsonl"):
            r = json.loads(l)
            if r["id"] not in _mi and r["title"]: _ext_meta[r["id"]] = r
    _ext_citers = defaultdict(list)
    for l in open(D / "corpus.jsonl"):
        w = json.loads(l)
        if w["work_id"] in _mi:
            for x in set(w["referenced_works"] or []):
                if x in _ext_meta: _ext_citers[x].append(_mi[w["work_id"]])
    EXT = sorted([x for x in _ext_meta if len(_ext_citers[x]) >= 20], key=lambda x: -len(_ext_citers[x]))
    _ei = {x: n_map + k for k, x in enumerate(EXT)}
    for l in open(D / "corpus.jsonl"):
        w = json.loads(l)
        if w["work_id"] in _mi:
            extra = sorted({_ei[x] for x in (w["referenced_works"] or []) if x in _ei})
            if extra: _refs[_mi[w["work_id"]]] = _refs.get(_mi[w["work_id"]], []) + extra
    ext_x = [int(np.mean([qx[k] for k in _ext_citers[x]])) for x in EXT]
    ext_y = [int(np.mean([qy[k] for k in _ext_citers[x]])) for x in EXT]
    def _ext_kind(x):
        if x in papers: return "IB paper without an abstract"
        if x in allp: return "paper in our journals, not an IB paper"
        t = _ext_meta[x]["type"]
        return {"book": "book", "book-chapter": "book chapter"}.get(t, "paper in another outlet")
    def _ext_label(x):
        m = _ext_meta[x]
        a = cite_names(m["authors"] or [], m["n_authors"] or len(m["authors"] or [])) or (m["venue"] or "")
        return f"{a} {m['year'] or ''}".strip()
    ext_meta_out = [[_ext_meta[x]["title"], ", ".join(_ext_meta[x]["authors"] or []) + (" et al." if (_ext_meta[x]["n_authors"] or 0) > 3 else ""),
                     _ext_meta[x]["venue"] or "", _ext_meta[x]["doi"] or "", _ext_kind(x)] for x in EXT]
    cite_off, cite_to = [0], []
    for k in range(n_map):
        cite_to += _refs.get(k, []); cite_off.append(len(cite_to))
    def _short(w):
        return cite_label(w, paren=False)
    CH = 2000
    map_files = {
        "points": {"n": n_map, "ne": len(EXT), "x": qx.tolist() + ext_x, "y": qy.tolist() + ext_y, "t": tarr.tolist(),
                   "yr": [w["year"] for w in W] + [_ext_meta[x]["year"] or 1970 for x in EXT], "j": [jidx[w["journal"]] for w in W], "p": pull.tolist(),
                   "f": [FL.get(r["work_id"], 0) for r in L], "y0": min(w["year"] for w in W), "y1": max(w["year"] for w in W), "chunk": CH,
                   "journals": [{"abbr": j, "name": journals[j]["name"], "group": journals[j]["group"]} for j in jlist],
                   "topics": topics_out, "regions": sorted(regions_out, key=lambda r: -r["n"])},
        "meta": [[[w["title"], w["authors"], w["doi"], author_pairs(w), w["more"], "; ".join(sorted(_winst.get(w["id"], ())))] for w in W[s:s + CH]] for s in range(0, n_map, CH)],
        "cites": {"o": cite_off, "e": cite_to, "lb": [_short(w) for w in W] + [_ext_label(x) for x in EXT], "xm": ext_meta_out},
    }
site = {
    "n_papers_fmt": f"{len(papers):,}", "n_mapped_fmt": f"{n_map:,}", "n_journals": len(cov), "n_map_journals": len(cov),
    "start_year": S["start_year"], "end_year": S["end_year"], "n_years": S["end_year"] - S["start_year"] + 1,
    "n_scholars_fmt": f"{len(scholars):,}", "active_since": ACTIVE_SINCE,
    "periods": [[2020, 2026, "2020 or later"], [2010, 2019, "2010 to 2019"], [2000, 2009, "2000 to 2009"], [1990, 1999, "1990 to 1999"], [1960, 1989, "before 1990"]],
    "jlist": [journals[j]["name"] for j in SJ],
    "data_date": "10 December 2026", "zenodo_doi": None,
    "repo_url": "https://github.com/yuli1990star/whatisib", "map_ready": map_files is not None,
}

# ---- render
if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC / "static", OUT / "static")
# home-page prototypes (unlinked): pages from site_src/lab, data from lab/ (files starting with _ stay local)
if (SRC / "lab").exists():
    shutil.copytree(SRC / "lab", OUT / "lab")
    for f in (ROOT / "lab").glob("[!_]*.json"): shutil.copy(f, OUT / "lab" / f.name)
(OUT / "CNAME").write_text("whatisib.org\n")      # GitHub Pages custom domain
(OUT / ".nojekyll").write_text("")
env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape())
env.filters["authlinks"] = author_links
import sys as _sys; _sys.path.insert(0, str(ROOT / "src"))
from chapters import CHAPTERS
NAV = {"chapters": [{"n": i + 1, "slug": c["slug"], "q": c["q"]} for i, c in enumerate(CHAPTERS)],
       "explore": [{"id": "map", "label": "Semantic map", "href": "/explore/map/"},
                   {"id": "themes", "label": "Theme browser", "href": "/themes/"},
                   {"id": "topics", "label": "Topic lifecycles", "href": "/explore/topics/"},
                   {"id": "citations", "label": "Citation network", "href": "/explore/citations/"},
                   {"id": "scholars", "label": "Scholars", "href": "/scholars/"},
                   {"id": "institutions", "label": "Institutions", "href": "/institutions/"},
                   {"id": "method", "label": "About", "href": "/about/"}]}
env.globals["nav"] = NAV
VER = datetime.datetime.now().strftime("%Y%m%d%H%M")
def render(tpl, path, **kw):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    html = env.get_template(tpl).render(s=site, **kw)
    html = _re.sub(r'(/static/[^"?]+\.(?:js|css))"', rf'\1?v={VER}"', html)     # new builds are fetched fresh, not from cache
    html = _re.sub(r'<a href="(https?://(?!(?:www\.)?whatisib\.org)[^"]+)"(?! target)', r'<a href="\1" target="_blank" rel="noopener"', html)   # outside links open in a new tab
    p.write_text(html)

(OUT / "method").mkdir(exist_ok=True)
(OUT / "method" / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0; url=/about/"><link rel="canonical" href="https://whatisib.org/about/"><script>location.replace("/about/"+location.hash)</script><a href="/about/">This page is now About</a>')
if map_files:
    (OUT / "static" / "map" / "meta").mkdir(parents=True)
    (OUT / "static" / "map" / "points.json").write_text(json.dumps(map_files["points"], separators=(",", ":")))
    (OUT / "static" / "map" / "cites.json").write_text(json.dumps(map_files["cites"], ensure_ascii=False, separators=(",", ":")))
    for k, chunk in enumerate(map_files["meta"]):
        (OUT / "static" / "map" / "meta" / f"{k}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")))
# ---- themes
import re as _re
from collections import Counter as _C
td_f = D / "topic_details.json"
if map_files and td_f.exists():
    TD = json.load(open(td_f)); wins = TD["windows"]
    total = [0] * len(wins)
    for t in TD["topics"].values():
        for k, v in enumerate(t["by_window"]): total[k] += v
    last = max(k for k, w in enumerate(wins) if w + 4 <= S["end_year"] - 2)      # last complete 5-year window
    first = min(k for k in range(len(wins)) if total[k] >= 50)
    ks = list(range(first, last + 1))
    def series(t):
        return [t["by_window"][k] / total[k] for k in ks]
    def svg(vals, w, h, axis=False):
        top = max(vals) or 1
        pad = 22 if axis else 4
        pts = [(pad + i * (w - 2 * pad) / (len(vals) - 1), h - 6 - v / top * (h - 20)) for i, v in enumerate(vals)]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        tip = "; ".join(f"{wins[k]}-{wins[k] + 4}: {100 * v:.1f}%" for k, v in zip(ks, vals))
        out = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{tip}"><title>{tip}</title>']
        if axis:
            out.append(f'<line x1="4" x2="{w - 4}" y1="{h - 6}" y2="{h - 6}" stroke="#D5DAD6"/>')
            for i, k in enumerate(ks):
                x, y = pts[i]
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#1F4E79"><title>{wins[k]} to {wins[k] + 4}: {100 * vals[i]:.1f}% of IB papers</title></circle>')
                if i % 2 == 0 or i == len(ks) - 1:
                    out.append(f'<text x="{x:.1f}" y="{h + 12}" font-size="11" text-anchor="middle" fill="#5B6670" font-family="Sans, sans-serif">{wins[k]}</text>')
            mx = max(range(len(vals)), key=lambda i: vals[i])
            out.append(f'<text x="{pts[mx][0]:.1f}" y="{pts[mx][1] - 10:.1f}" font-size="12" text-anchor="middle" fill="#17212B" font-family="Sans, sans-serif">{100 * vals[mx]:.1f}%</text>')
            if mx != len(vals) - 1:
                out.append(f'<text x="{pts[-1][0]:.1f}" y="{pts[-1][1] - 10:.1f}" font-size="12" text-anchor="middle" fill="#17212B" font-family="Sans, sans-serif">{100 * vals[-1]:.1f}%</text>')
        out.append(f'<polyline points="{line}" fill="none" stroke="#1F4E79" stroke-width="2" stroke-linejoin="round"/>')
        if not axis:
            out.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="2.5" fill="#1F4E79"/>')
        out.append("</svg>")
        if axis:
            out[0] = out[0].replace(f'viewBox="0 0 {w} {h}"', f'viewBox="0 -4 {w} {h + 20}"').replace(f'height="{h}"', f'height="{h + 20}"')
        return "".join(out)
    def cspark(vals, w, h, col, pk):
        """Small line in the area's colour, with the peak window marked."""
        top = max(vals) or 1
        pts = [(4 + i * (w - 8) / (len(vals) - 1), h - 4 - v / top * (h - 10)) for i, v in enumerate(vals)]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        tip = "; ".join(f"{wins[k]} to {wins[k] + 4}: {100 * v:.1f}%" for k, v in zip(ks, vals))
        return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{tip}"><title>{tip}</title>'
                f'<polygon points="4,{h - 4} {line} {w - 4},{h - 4}" fill="{col}" opacity=".15"/>'
                f'<polyline points="{line}" fill="none" stroke="{col}" stroke-width="2"/>'
                f'<circle cx="{pts[pk][0]:.1f}" cy="{pts[pk][1]:.1f}" r="3.5" fill="{col}" stroke="#fff" stroke-width="1.5"/></svg>')
    slug = lambda x: _re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
    dir_ids = {sc["id"] for sc in scholars}
    jcount = defaultdict(_C)
    for r in L:
        jcount[r["topic"]][papers[r["work_id"]]["journal"]] += 1
    t_main = {r["work_id"]: r["topic"] for r in L}
    regions_pg = []
    for k, reg in enumerate(regions_out):
        tl = []
        for t in sorted((int(t) for t, d in TD["topics"].items() if d["region"] == k), key=lambda t: -TD["topics"][str(t)]["n"]):
            d = TD["topics"][str(t)]; lab = topics_out[t]["label"]
            sv = series(d); pk = max(range(len(sv)), key=lambda i: sv[i])
            tl.append({"label": lab, "slug": slug(lab), "n": d["n"], "spark": cspark(sv, 170, 32, topics_out[t]["colour"], pk), "t": t,
                       "peak": f"{wins[ks[pk]]} to {wins[ks[pk]] + 4}", "peak_share": f"{100 * sv[pk]:.1f}%"})
        regions_pg.append({"label": reg["label"], "slug": slug(reg["label"]), "k": k, "topics": tl, "colour": topics_out[tl[0]["t"]]["colour"] if tl else "#888"})
    regions_pg.sort(key=lambda r: -sum(t["n"] for t in r["topics"]))
    authors_all = authors
    for r in regions_pg:
        for t in r["topics"]:
            d = TD["topics"][str(t["t"])]
            page = {"label": t["label"], "region": r["label"], "region_slug": slug(r["label"]), "n": d["n"], "desc": None,
                    "journals": ", ".join(f"{j} ({c})" for j, c in jcount[t["t"]].most_common(4)),
                    "chart": svg(series(d), 560, 150, axis=True),
                    "central": [dict(papers[w], journal=journals[papers[w]["journal"]]["name"]) for w in d["central"] if w in papers][:8],
                    "also_n": d.get("also_n", 0),
                    "also": [dict(papers[w], journal=journals[papers[w]["journal"]]["name"],
                                  main=topics_out[t_main[w]]["label"], main_slug=slug(topics_out[t_main[w]]["label"]))
                             for w in d.get("also", []) if w in papers][:8],
                    "authors": [{"id": a, "name": authors_all[a]["name"], "n": n, "page": a in dir_ids} for a, n in d["top_authors"] if a in authors_all]}
            render("theme.html", f"themes/{t['slug']}/index.html", page="themes", t=page, w1=f"{wins[last]} to {wins[last] + 4}",
                   partial=f"{wins[last] + 5} onward")
    _lc = {d["label"]: d for d in json.load(open(D / "site" / "lifecycle.json"))["topics"].values()}
    tmap = [{"area": r["label"], "aslug": r["slug"], "topics": [
        {"label": t["label"], "slug": t["slug"], "n": t["n"], "colour": topics_out[t["t"]]["colour"],
         "recent": sum(v for w, v in zip(wins, TD["topics"][str(t["t"])]["by_window"]) if w >= 2015),
         "sh": [round(v, 4) for v in series(TD["topics"][str(t["t"])])],
         "early": _lc.get(t["label"], {}).get("early"), "late": _lc.get(t["label"], {}).get("late"), "change": _lc.get(t["label"], {}).get("change")}
        for t in r["topics"]]} for r in regions_pg]
    render("themes.html", "themes/index.html", page="themes", regions=regions_pg, n_topics=len(TD["topics"]),
           w0=wins[first], w1=wins[last] + 4, tmap=json.dumps(tmap, ensure_ascii=False, separators=(",", ":")),
           lc_p0=json.load(open(D / "site" / "lifecycle.json")).get("p0", "1995 to 2004"), lc_p1=json.load(open(D / "site" / "lifecycle.json")).get("p1", "2015 to 2024"))
# ---- chapters
SD = D / "site"
ld = lambda n: json.load(open(SD / n))
DR = json.load(open(D / "drift.json"))
GR, AR, CI, LC, GE, JO, TH = (ld(n) for n in ["growth.json", "areas.json", "citations.json", "lifecycle.json", "geography.json", "journals.json", "theories.json"])
P = lambda v, d=0: f"{100 * v:.{d}f}%"
wix = lambda y: CI["windows"].index(y)
def gsum(y0, y1, keys=None):
    return sum(v[y - 1970] for k, v in GR["series"].items() if keys is None or k in keys for y in range(y0, y1 + 1))
areas_ix = {a: i for i, a in enumerate(AR["areas"])}
ash = lambda a, y: AR["share"][areas_ix[a]][AR["windows"].index(y)]
lct = {d["label"]: d for d in LC["topics"].values()}
rg = lambda r, y: GE["share"][GE["regions"].index(r)][GE["windows"].index(y)]
dsim = lambda j, y: DR["similarity"][j][DR["windows"].index(f"{y}-{y + 4}")]
cs = CI["share"]
N = {
 "n_ib": f"{len(papers):,}", "partial": GR["partial_year"],
 "per_year_now": f"{round(gsum(2020, 2024) / 5, -1):,.0f}", "per_year_1975": f"{round(gsum(1975, 1979) / 5):,}",
 "share_other_now": P(gsum(2020, 2024, ["Other journals"]) / gsum(2020, 2024)),
 "fin_trade_1975": P(ash("International finance and investment", 1975) + ash("Trade and development", 1975)),
 "fin_trade_2020": P(ash("International finance and investment", 2020) + ash("Trade and development", 2020)),
 "inst_1990": P(ash("Institutions, politics and governance", 1990)), "inst_2020": P(ash("Institutions, politics and governance", 2020)),
 "sus_2020": P(ash("Sustainability and CSR", 2020), 1),
 "smj_cite_peak": P(max(v for v in cs["Strategy"] if v)), "smj_cite_now": P(cs["Strategy"][wix(2020)]),
 "self_cite_1990": P(cs["IB journals"][wix(1990)]), "self_cite_now": P(cs["IB journals"][wix(2020)]),
 "smj_sim_1980": f"{dsim('SMJ', 1980):.3f}", "smj_sim_1995": f"{dsim('SMJ', 1995):.3f}", "smj_sim_2020": f"{dsim('SMJ', 2020):.3f}",
 "aer_sim_1980": f"{dsim('AER', 1980):.3f}", "aer_sim_2020": f"{dsim('AER', 2020):.3f}",
 **{f"ov_{j.lower()}_{y}": f"{DR['overlap'][j][(y - 1980) // 5] * 10:.1f}" for j in DR.get("overlap", {}) for y in range(1980, 2025, 5)},
 "smj_to_ib_peak": P(max(v for v in CI["smj_to_ib"] if v), 1), "smj_to_ib_now": P(CI["smj_to_ib"][wix(2020)], 1),
 "fin_cite_1980": P(cs["Finance"][wix(1980)]), "fin_cite_now": P(cs["Finance"][wix(2020)], 1),
 "aer_cite_1980": P(cs["Economics"][wix(1980)]), "jm_cite_peak": P(max(v for v in cs["Marketing"] if v), 1), "jm_cite_now": P(cs["Marketing"][wix(2020)], 1),
 "ijv_early": P(lct["International joint ventures"]["early"], 1), "ijv_late": P(lct["International joint ventures"]["late"], 1),
 "nm_ratio": f"{lct['Nonmarket and political strategy']['late'] / lct['Nonmarket and political strategy']['early']:.0f}x",
 "na_1975": P(rg("North America", 1975)), "na_2020": P(rg("North America", 2020)), "eu_2020": P(rg("Europe", 2020)),
 "ea_2020": P(rg("East Asia", 2020)), "oc_2020": P(rg("Oceania", 2020)),
 "cross_1975": P(GE["cross_country"][0]), "cross_2020": P(GE["cross_country"][-1]),
 "inst_now": P(TH["share"]["Institutional theory"][-1], 1), "any_theory_now": P(TH["any"][-1]), "n_theories": len(TH["share"]),
 "intl_now": P(TH["share"]["Internalization and transaction costs"][-1], 1), "legit_now": P(TH["share"]["Stakeholder theory and legitimacy"][-1], 1),
 "dyncap_now": P(TH["share"]["Dynamic capabilities"][-1], 1),
 "team_1975": f"{GE['mean_authors'][0]:.1f}", "team_2020": f"{GE['mean_authors'][-1]:.1f}",
}
# ---- theories: one colour per theory, used on the cards and in the comparison chart (ordered by use in 2015 to 2024)
_PTn = json.load(open(SD / "paper_theories.json")) if (SD / "paper_theories.json").exists() else {"names": [], "papers": {}}
_tc = Counter(_PTn["names"][t] for w, ts in _PTn["papers"].items() if w in papers and 2015 <= papers[w]["year"] <= 2024 for t in ts)
THEORY_ORDER = sorted(_PTn["names"], key=lambda n: -_tc[n])
_TPAL = ["#4E79A7", "#F28E2B", "#E15759", "#59A14F", "#B07AA1", "#499894", "#C99A12", "#9C755F", "#D37295", "#1F5F8B",
         "#17A2B8", "#7A5195", "#5F9E3A", "#C0392B", "#6F8FAF", "#8C6D31"]
THEORY_COL = {n: _TPAL[i % len(_TPAL)] for i, n in enumerate(THEORY_ORDER)}
# ---- chapter 1: IB papers in the other journals, and the papers the field builds on
OUTW = list(range(1980, 2025, 5))
_ot, _oi = defaultdict(Counter), defaultdict(Counter)
for _w in allp.values():
    if journals[_w["journal"]]["group"] in ("ib_anchor", "ib_corpus") or not 1980 <= _w["year"] <= 2024: continue
    _k = (_w["year"] - 1980) // 5 * 5 + 1980
    _ot[_w["journal"]][_k] += 1
    if _w["ib"]: _oi[_w["journal"]][_k] += 1
OUTJ = ["SMJ", "JMS", "AER", "AMJ", "JM", "JOM", "AMR", "JF", "OrgSci", "MS", "SEJ", "ASQ", "JAP"]
OUTS = {j: [round(_oi[j][k] / _ot[j][k], 4) if _ot[j][k] >= 30 else None for k in OUTW] for j in OUTJ}
_osh = lambda j, k: OUTS[j][OUTW.index(k)]
# references from each other journal that go to the IB journals (within the 21 journals)
_jof = {w["work_id"]: w["journal"] for w in _corpus}
_IBJS = {j for j in journals if journals[j]["group"] in ("ib_anchor", "ib_corpus")}
_rt, _ri = defaultdict(Counter), defaultdict(Counter)
for _w in _corpus:
    if _w["journal"] in _IBJS or not 1980 <= _w["year"] <= 2024: continue
    _k = (_w["year"] - 1980) // 5 * 5 + 1980
    for _r in _w.get("referenced_works") or []:
        if _r in _jof: _rt[_w["journal"]][_k] += 1; _ri[_w["journal"]][_k] += _jof[_r] in _IBJS
INTOJ = [j for j in journals if j not in _IBJS]
INTO = {j: [round(_ri[j][k] / _rt[j][k], 4) if _rt[j][k] >= 100 else None for k in OUTW] for j in INTOJ}
N.update({"into_jms_now": P(INTO["JMS"][-1], 1), "into_smj_now": P(INTO["SMJ"][-1], 1), "into_smj_peak": P(max(v for v in INTO["SMJ"] if v), 1),
          "into_aer_now": P(INTO["AER"][-1], 1), "into_jf_now": P(INTO["JF"][-1], 1)})
_peak = lambda j: max((v, k) for k, v in zip(OUTW, OUTS[j]) if v is not None)
_ind = Counter(map_files["cites"]["e"]) if map_files else Counter()
CANON = []
_cbc = {w["work_id"]: w.get("cited_by_count") or 0 for w in _corpus}   # all citations OpenAlex counts, from any source
_cy0 = 1975; _cyrs = list(range(_cy0, GR["partial_year"]))
_cits_by = defaultdict(Counter)        # map index of a cited paper -> year of each citing IB paper
if map_files:
    _o, _e = map_files["cites"]["o"], map_files["cites"]["e"]
    for _k in range(n_map):
        for _t in _e[_o[_k]:_o[_k + 1]]:
            if _t < n_map: _cits_by[_t][W[_k]["year"]] += 1
for _d0 in (1970, 1980, 1990, 2000, 2010):
    _sel = sorted([k for k in range(n_map) if _d0 <= W[k]["year"] < _d0 + 10], key=lambda k: -_ind[k])[:4]
    for k in _sel:
        _a = [x.strip() for x in (W[k]["authors"] or "").replace(" et al.", "").split(",") if x.strip()]
        _sn = lambda s: s.split()[-1] if s.split() else s
        _au = _sn(_a[0]) if len(_a) == 1 else (f"{_sn(_a[0])} and {_sn(_a[1])}" if len(_a) == 2 else f"{_sn(_a[0])} et al.")
        CANON.append({"decade": f"{_d0}s", "label": cite_label(W[k]), "title": W[k]["title"], "journal": W[k]["journal"],
                      "n": _ind[k], "doi": W[k]["doi"], "area": topics_out[L[k]["topic"]]["region"], "year": W[k]["year"],
                      "by": [_cits_by[k][y] for y in _cyrs], "total": _cbc.get(W[k]["id"], 0)})
REGION_COL = (labels.get("region_colours") or REGION_PALETTE) if map_files else []
REGION_NAME = [(labels.get("regions") or {}).get(str(k)) for k in range(len(REGION_COL))]
def CANON_LABEL(k):
    return f"{cite_label(W[k])}, \u201c{W[k]['title']}\u201d"
_canon_d = lambda d: [c for c in CANON if c["decade"] == d]
N.update({
 "smj_ib_peak": P(_peak("SMJ")[0]), "smj_ib_peak_w": f"{_peak('SMJ')[1]} to {_peak('SMJ')[1] + 4}", "smj_ib_now": P(_osh("SMJ", 2020)),
 "jms_ib_peak": P(_peak("JMS")[0]), "jms_ib_now": P(_osh("JMS", 2020)), "amj_ib_peak": P(_peak("AMJ")[0]), "amj_ib_now": P(_osh("AMJ", 2020)),
 "aer_ib_now": P(_osh("AER", 2020)), "jm_ib_peak": P(_peak("JM")[0]), "jm_ib_now": P(_osh("JM", 2020)),
 "canon_top": max(CANON, key=lambda c: c["n"])["label"], "canon_top_n": f"{max(c['n'] for c in CANON):,}",
 "canon_1980": _canon_d("1980s")[0]["label"], "canon_1980_n": f"{_canon_d('1980s')[0]['n']:,}",
 "canon_1990": _canon_d("1990s")[0]["label"], "canon_1990_n": f"{_canon_d('1990s')[0]['n']:,}",
 "canon_2000": _canon_d("2000s")[0]["label"], "canon_2000_n": f"{_canon_d('2000s')[0]['n']:,}",
 "canon_2010": _canon_d("2010s")[0]["label"], "canon_2010_n": f"{_canon_d('2010s')[0]['n']:,}",
 "n_cite_links": f"{len(map_files['cites']['e']):,}" if map_files else "",
})
def _chord_stats():
    k_reg = [r["region"] for r in L]; nr = len(REGION_COL); M = [[0] * nr for _ in range(nr)]
    o, e = map_files["cites"]["o"], map_files["cites"]["e"]
    for s in range(n_map):
        for t in e[o[s]:o[s + 1]]:
            if t < n_map: M[k_reg[s]][k_reg[t]] += 1
    out = [sum(r) for r in M]; inn = [sum(M[a][b_] for a in range(nr)) for b_ in range(nr)]
    self_ = [M[k][k] / out[k] if out[k] else 0 for k in range(nr)]
    tot = sum(out); cross = 1 - sum(M[k][k] for k in range(nr)) / tot
    return M, out, inn, self_, cross
CM, C_OUT, C_IN, C_SELF, C_CROSS = _chord_stats()
_rn = lambda k: REGION_NAME[k]
_kmax_in = max(range(len(C_IN)), key=lambda k: C_IN[k]); _ks = sorted(range(len(C_SELF)), key=lambda k: -C_SELF[k])
N.update({"ch_cross": P(C_CROSS), "ch_top": _rn(_kmax_in), "ch_top_share": P(C_IN[_kmax_in] / sum(C_IN)),
          "ch_self_hi": _rn(_ks[0]), "ch_self_hi_v": P(C_SELF[_ks[0]]), "ch_self_lo": _rn(_ks[-1]), "ch_self_lo_v": P(C_SELF[_ks[-1]]),
          "ch_self_min": P(min(C_SELF)), "ch_self_max": P(max(C_SELF))})
# ---- per-journal counts for charts that can be filtered by journal; geography at the time of publication
import pycountry_convert as _pcc, pycountry as _pyc
_CNAME = {"KR": "South Korea", "TW": "Taiwan region", "HK": "Hong Kong SAR", "MO": "Macao SAR", "CN": "Mainland China", "GB": "United Kingdom",
          "US": "United States", "RU": "Russia", "IR": "Iran", "VN": "Vietnam", "CZ": "Czech Republic", "TR": "Turkey"}
def cname(c):
    if c in _CNAME: return _CNAME[c]
    x = _pyc.countries.get(alpha_2=c); return (getattr(x, "common_name", None) or x.name) if x else c
def continent(c):
    if c in ("US", "CA"): return "North America"
    try: k = _pcc.country_alpha2_to_continent_code(c)
    except Exception: return "Other"
    return {"NA": "Latin America", "SA": "Latin America", "EU": "Europe", "AS": "Asia", "OC": "Oceania", "AF": "Africa"}.get(k, "Other")
CONTS = ["North America", "Europe", "Asia", "Oceania", "Latin America", "Africa"]
def write_home_data():
    """Home page: search (titles plus keyword tags from abstracts; no abstract text) and the globe of institutions."""
    (OUT / "static" / "home").mkdir(parents=True, exist_ok=True)
    _st = json.load(open(D / "search_terms.json")) if (D / "search_terms.json").exists() else {"vocab": [], "tags": {}}
    _used = sorted({t for w in W for t in _st["tags"].get(w["id"], [])}); _ui = {t: k for k, t in enumerate(_used)}
    (OUT / "static" / "home" / "search.json").write_text(json.dumps({
        "vocab": [_st["vocab"][t] for t in _used],
        "ti": [[w["title"], (w["doi"] or "").replace("https://doi.org/", "")] for w in W],
        "tg": [[_ui[t] for t in _st["tags"].get(w["id"], [])] for w in W]}, ensure_ascii=False, separators=(",", ":")))
    # search suggestions: each term with the number of mapped papers that use it in the title or abstract
    def _toks(s):
        s = "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower()
        return re.sub(r"[^a-z0-9]+", " ", s).split()
    _vset = {g: k for k, g in enumerate(_st["vocab"])}
    _df = Counter()
    for w in W:
        tk = _toks(w["title"]); have = set()
        for n_ in (1, 2, 3):
            for i_ in range(len(tk) - n_ + 1):
                g = " ".join(tk[i_:i_ + n_])
                if g in _vset: have.add(_vset[g])
        have |= set(_st["tags"].get(w["id"], []))
        _df.update(have)
    (OUT / "static" / "home" / "terms.json").write_text(json.dumps(
        sorted([[_st["vocab"][k], n] for k, n in _df.items() if n >= 2], key=lambda r: -r[1]), separators=(",", ":")))
    _GCC = {"North America": "#4E79A7", "Europe": "#59A14F", "Asia": "#E15759", "Oceania": "#F28E2B", "Latin America": "#B07AA1", "Africa": "#C99A12"}
    _geo = json.load(open(D / "inst_geo.json")) if (D / "inst_geo.json").exists() else {}
    _wi, _iname = {}, {}
    for l in open(D / "corpus.jsonl"):
        r = json.loads(l)
        if r["work_id"] not in papers: continue
        s = set()
        for a in r["authors"]:
            for i in a.get("institutions") or []:
                if i.get("inst_id") in _geo: s.add(i["inst_id"]); _iname.setdefault(i["inst_id"], (i.get("name"), i.get("country")))
        _wi[r["work_id"]] = s
    _il = sorted({i for w in W for i in _wi.get(w["id"], ())}); _ix = {i: k for k, i in enumerate(_il)}
    (OUT / "static" / "home" / "globe.json").write_text(json.dumps({
        "cont": [[c, _GCC[c]] for c in CONTS],
        "inst": [[_geo[i][0], _geo[i][1], _iname[i][0], CONTS.index(continent(_iname[i][1])) if _iname[i][1] and continent(_iname[i][1]) in CONTS else -1] for i in _il],
        "pi": [sorted(_ix[i] for i in _wi.get(w["id"], ())) for w in W]}, ensure_ascii=False, separators=(",", ":")))
if map_files: write_home_data()
JLIST = list(journals)
_REG_OF = {r["work_id"]: r["region"] for r in L} if map_files else {}
GEOW = list(range(1975, GR["partial_year"]))      # yearly, shown as a three-year rolling average
YRS = list(range(1980, GR["partial_year"]))
_z = lambda n: [0] * n
GEOJ = {j: {"tot": _z(len(GEOW)), "s": {c: _z(len(GEOW)) for c in CONTS}} for j in JLIST}
COLT = ["Single author", "One institution", "Several institutions, one country", "Several countries"]
COLJ = {j: {"tot": _z(len(YRS)), "s": {c: _z(len(YRS)) for c in COLT}} for j in JLIST}
PER = {"1995 to 2004": (1995, 2004), "2005 to 2014": (2005, 2014), "2015 to 2024": (2015, 2024)}
CTRY = {p: Counter() for p in PER}; INST = {p: Counter() for p in PER}
CTRY_Y = defaultdict(Counter)                      # country -> year -> fractional authorship
INST_ROWS = []                                     # (institution, country, journal, year, map area, weight) for the institutions table
INST_CTRY = {}
ARC_Y = defaultdict(lambda: {"n": 0, "xb": 0, "nodes": Counter(), "pairs": Counter()})   # co-authorship between countries, by year
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] not in papers: continue
    y, j = w["year"], w["journal"]
    aff = []
    for a in w["authors"]:
        insts = a.get("institutions") or []
        pi = printed_inst(insts, a.get("raw_affiliation"))
        c = next((i.get("country") for i in insts if i.get("name") == pi and i.get("country")), None)
        if pi and c: aff.append((pi, c))
    if aff:
        wt = 1 / len(aff)
        if y in GEOW:
            k = GEOW.index(y)
            GEOJ[j]["tot"][k] += 1
            for pi, c in aff:
                cc = continent(c)
                if cc in CONTS: GEOJ[j]["s"][cc][k] += wt
        for p, (a0, a1) in PER.items():
            if a0 <= y <= a1:
                for pi, c in aff: CTRY[p][c] += wt; INST[p][pi] += wt
        _reg = _REG_OF.get(w["work_id"], -1)
        for pi, c in aff:
            CTRY_Y[c][y] += wt; INST_ROWS.append((pi, j, y, _reg, wt)); INST_CTRY.setdefault(pi, Counter())[c] += 1
        _cs = sorted({c for _, c in aff})
        ARC_Y[y]["n"] += 1; ARC_Y[y]["xb"] += len(_cs) > 1
        for c in _cs: ARC_Y[y]["nodes"][c] += 1
        for _a in range(len(_cs)):
            for _b in range(_a + 1, len(_cs)): ARC_Y[y]["pairs"][(_cs[_a], _cs[_b])] += 1
        if y in YRS:
            kk = YRS.index(y)
            typ = "Single author" if w["n_authors"] == 1 else ("One institution" if len({x[0] for x in aff}) <= 1 else
                  ("Several institutions, one country" if len({x[1] for x in aff}) <= 1 else "Several countries"))
            COLJ[j]["tot"][kk] += 1; COLJ[j]["s"][typ][kk] += 1
for j in JLIST:
    for c in CONTS: GEOJ[j]["s"][c] = [round(v, 2) for v in GEOJ[j]["s"][c]]
JGROUPS = {"IB journals": [j for j in JLIST if journals[j]["group"] in ("ib_anchor", "ib_corpus")],
           "Leading management journals": [j for j in ("SMJ", "AMJ", "AMR", "ASQ", "OrgSci", "MS") if j in JLIST]}
JNAMES = {j: journals[j]["name"] for j in JLIST}
def _geo_share(cont, p0):
    ks = [GEOW.index(y) for y in range(p0, p0 + 5) if y in GEOW]
    tot = sum(GEOJ[j]["s"][c][k] for c in CONTS for j in JLIST for k in ks)
    return sum(GEOJ[j]["s"][cont][k] for j in JLIST for k in ks) / tot if tot else 0
def _col_share(typ, y0, y1):
    ks = [YRS.index(y) for y in range(y0, y1 + 1) if y in YRS]
    t = sum(COLJ[j]["tot"][k] for j in JLIST for k in ks); return sum(COLJ[j]["s"][typ][k] for j in JLIST for k in ks) / t if t else 0
_cs = lambda p: sum(CTRY[p].values())
_ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"] + [f"{k}th" for k in range(11, 200)]
_top_c = CTRY["2015 to 2024"].most_common(1)[0][0]
_top_i = INST["2015 to 2024"].most_common(1)[0][0]
N.update({
 "na_1975": P(_geo_share("North America", 1975)), "na_2020": P(_geo_share("North America", 2020)), "eu_2020": P(_geo_share("Europe", 2020)),
 "as_1975": P(_geo_share("Asia", 1975)), "as_2020": P(_geo_share("Asia", 2020)), "oc_2020": P(_geo_share("Oceania", 2020)),
 "la_2020": P(_geo_share("Latin America", 2020), 1), "af_2020": P(_geo_share("Africa", 2020), 1),
 "top_ctry": cname(_top_c), "top_ctry_v": P(CTRY["2015 to 2024"][_top_c] / _cs("2015 to 2024")),
 "us_early": P(CTRY["1995 to 2004"]["US"] / _cs("1995 to 2004")), "us_late": P(CTRY["2015 to 2024"]["US"] / _cs("2015 to 2024")),
 "cn_early": P(CTRY["1995 to 2004"]["CN"] / _cs("1995 to 2004"), 1), "cn_late": P(CTRY["2015 to 2024"]["CN"] / _cs("2015 to 2024")),
 "gb_late": P(CTRY["2015 to 2024"]["GB"] / _cs("2015 to 2024")),
 "n_ctry": len([c for c in CTRY_Y if c and sum(CTRY_Y[c].values()) > 0]), "cn_rank_now": _ORD[sorted(CTRY_Y, key=lambda c: -(CTRY_Y[c][GR["partial_year"] - 1] + CTRY_Y[c][GR["partial_year"] - 2])).index("CN")],
 "top_inst": _top_i, "top_inst_early": INST["1995 to 2004"].most_common(1)[0][0],
 **{f"inst_{k}_3": ", ".join(i for i, _ in INST[p].most_common(2)) + ", and " + INST[p].most_common(3)[2][0]
    for k, p in (("early", "1995 to 2004"), ("mid", "2005 to 2014"), ("late", "2015 to 2024"))},
 "single_1980": P(_col_share("Single author", 1980, 1989)), "single_now": P(_col_share("Single author", 2020, 2024)),
 "multictry_1980": P(_col_share("Several countries", 1980, 1989)), "multictry_now": P(_col_share("Several countries", 2020, 2024)),
})
EV = json.load(open(D / "events.json"))
_ev = {e["event"]: e for e in EV}
_evn = lambda name: _ev[name]["n"]
import statistics as _st
N.update({
 "ev_n": len(EV), "ev_zero": sum(1 for e in EV if e["n"] == 0), "ev_ten": sum(1 for e in EV if e["n"] >= 10),
 "ev_lag": f"{_st.median([e['lag'] for e in EV if e['lag'] is not None]):.0f}",
 "ev_papers": f"{sum(e['n'] for e in EV):,}",
 "ev_wall_soviet": _evn("Fall of the Berlin Wall") + _evn("Dissolution of the Soviet Union"),
 **{k: _evn(v) for k, v in {"ev_wto": "Founding of the WTO", "ev_gatt": "Uruguay Round of GATT", "ev_nafta": "North American Free Trade Agreement (NAFTA)", "ev_euro": "Introduction of the euro",
     "ev_asia": "Asian financial crisis", "ev_soviet": "Dissolution of the Soviet Union", "ev_wall": "Fall of the Berlin Wall", "ev_fcpa": "US FCPA and the OECD anti-bribery convention",
     "ev_covid": "COVID-19 pandemic", "ev_pop": "Rise of populism and deglobalization", "ev_trade": "US-China trade war", "ev_tech": "US-China tech decoupling and export controls",
     "ev_ukr": "Russia-Ukraine War", "ev_gfc": "Global financial crisis", "ev_terror": "September 11 attacks and terrorism", "ev_bri": "Belt and Road Initiative",
     "ev_brexit": "Brexit", "ev_paris": "Paris climate agreement", "ev_rana": "Rana Plaza collapse", "ev_ai": "Generative AI (ChatGPT)", "ev_ifrs": "Mandatory IFRS adoption"}.items()},
})

# ---- methods and data chapter (src/17_methods_data.py)
MD = json.load(open(ROOT / "data" / "site" / "methods.json"))
_d = MD["design"]["series"]; _tot = [sum(_d[k][i] for k in _d) for i in range(len(MD["design"]["x"]))]
_sh = lambda k, i: _d[k][i] / max(1, _tot[i])
N.update({"m_n": f"{MD['n_papers']:,}", "m_noabs": f"{MD['n_noabs']:,}", "m_nc": f"{MD['multi']['n']:,}",
          "m_quant_now": P(_sh("Quantitative", -1)), "m_causal_now": P(MD["ident"]["any"][-1] / MD["ident"]["tot"][-1]), "m_causal_90": P(MD["ident"]["any"][0] / MD["ident"]["tot"][0]), "m_ncausal": f"{sum(MD['ident']['tot']):,}", "m_qual_90": P(_sh("Qualitative", 2)), "m_qual_now": P(_sh("Qualitative", -1)),
          "m_conc_90": P(_sh("Conceptual", 2)), "m_conc_now": P(_sh("Conceptual", -1)),
          "m_multi_now": P(MD["multi"]["multi"][-1]), "m_multi_90": P(MD["multi"]["multi"][2]), "m_china_now": P(MD["multi"]["china"][-1]), "m_china_90": P(MD["multi"]["china"][2])})
fill = lambda t: t.format(**N)
win_ok = lambda arr, ws: arr
def chart_cfg(name):
    if name == "growth":
        yrs = [y for y in range(1970, GR["partial_year"])]
        ibj = ["JIBS", "MIR", "IBR", "JWB", "JIM", "GSJ", "JIBP"]
        cnt = defaultdict(Counter)
        for pp in papers.values(): cnt[pp["journal"]][pp["year"]] += 1
        others = sorted([j for j in cnt if j not in ibj], key=lambda j: -sum(cnt[j].values()))
        strong = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1"]
        soft = ["#C9D6E8", "#F6D2B0", "#F2C2C3", "#CFE5E3", "#CBE3C6", "#F7E9B8", "#E0CFDE", "#FFD7DC", "#DCCBBF", "#D9DEDB",
                "#BFD3E6", "#E8D3B9", "#D5E8D4", "#E6E0F0"]
        ser = {}
        for j in ibj + others: ser[j if j in ibj else journals[j]["name"]] = [cnt[j][y] for y in yrs]
        return {"kind": "stack", "x": yrs, "series": ser, "colours": strong + soft[:len(others)], "tall": True, "units": ["share", "number"], "unit": "number",
                "launches": [[1993, "IBR"], [1997, "JWB"], [1998, "JIM"], [2011, "GSJ"], [2018, "JIBP"]],
                "hlGroups": {"Other journals": [journals[j]["name"] for j in others]}}
    if name == "areas":
        grp = {"International finance and investment": "Finance, investment and trade", "Trade and development": "Finance, investment and trade",
               "The IB field itself": "IB field and global disruption", "Global disruption": "IB field and global disruption"}
        order = ["Internationalization and MNE strategy", "Institutions, politics and governance", "Finance, investment and trade",
                 "Culture and people", "Knowledge and innovation across borders", "Sustainability and CSR", "International marketing", "IB field and global disruption"]
        ser = {k: [0.0] * len(AR["windows"]) for k in order}
        for i, a in enumerate(AR["areas"]):
            for k, v in enumerate(AR["share"][i]): ser[grp.get(a, a)][k] += v
        return {"kind": "stack", "x": AR["windows"], "series": ser, "normalize": True, "window": True}
    if name == "drift":
        ks = ["SMJ", "AMJ", "JM", "AER", "JF", "JAP"]
        names = {"SMJ": "Strategy (SMJ)", "AMJ": "Management (AMJ)", "JM": "Marketing (JM)", "AER": "Economics (AER)", "JF": "Finance (JF)",
                 "JAP": "Organizational behaviour (JAP)"}
        cols = {"SMJ": "#F28E2B", "AMJ": "#76B7B2", "JM": "#B07AA1", "AER": "#4E79A7", "JF": "#E15759", "JAP": "#59A14F"}
        return {"kind": "orbit", "windows": [w.replace("-", " to ") for w in DR["windows"]],
                "fields": [{"key": k, "name": names[k], "colour": cols[k], "v": DR["overlap"][k]} for k in ks]}
    if name == "cites":
        return {"kind": "stack", "x": CI["windows"][1:], "series": {c: cs[c][1:] for c in CI["cats"]}, "normalize": True, "window": True}
    if name == "intoib":
        rows = sorted(INTOJ, key=lambda j: -(INTO[j][-1] or 0))
        return {"kind": "heat", "rows": [journals[j]["name"] for j in rows], "cols": [f"{w} to {w + 4}" for w in OUTW],
                "values": [INTO[j] for j in rows], "counts": [[_ri[j][w] for w in OUTW] for j in rows], "units": ["share", "number"],
                "tip": "{v} of its references to the 21 journals in {col} go to IB journals ({n} references)"}
    if name in ("theory_any", "theories", "theory_heat", "theory_trend"):
        PTn = ld("paper_theories.json"); names = PTn["names"]; pt = PTn["papers"]
        yrs = list(range(1980, GR["partial_year"]))
        tot = Counter(); anyc = Counter(); byt = defaultdict(Counter)
        for w, pp in papers.items():
            y = pp["year"]
            if y not in yrs: continue
            tot[y] += 1; ts = pt.get(w, [])
            if ts: anyc[y] += 1
            for t in ts: byt[names[t]][y] += 1
        roll = lambda cnt: [round(sum(cnt[z] for z in (y - 1, y, y + 1) if z in yrs) / max(1, sum(tot[z] for z in (y - 1, y, y + 1) if z in yrs)), 4) for y in yrs]
        if name == "theory_any":
            byj = {}
            for w, pp in papers.items():
                if pp["year"] in yrs:
                    d = byj.setdefault(pp["journal"], {"tot": [0] * len(yrs), "s": {"Uses a theory": [0] * len(yrs)}})
                    k = yrs.index(pp["year"]); d["tot"][k] += 1
                    if pt.get(w): d["s"]["Uses a theory"][k] += 1
            return {"kind": "lines", "x": yrs, "series": {"Uses a theory": roll(anyc)}, "names": {}, "fmt": "pct", "tickEvery": 5, "area": True,
                    "byJ": byj, "share": True, "roll": 1, "units": ["share", "number"]}
        if name == "theory_trend":
            y85 = [y for y in yrs if y >= 1985]; byj = {}
            for w, pp in papers.items():
                if pp["year"] not in y85: continue
                d = byj.setdefault(pp["journal"], {"tot": [0] * len(y85), "s": {n: [0] * len(y85) for n in THEORY_ORDER}})
                k = y85.index(pp["year"]); d["tot"][k] += 1
                for t in pt.get(w, []): d["s"][names[t]][k] += 1
            return {"kind": "lines", "x": y85, "series": {n: [0] * len(y85) for n in THEORY_ORDER}, "names": {}, "fmt": "pct", "tickEvery": 5,
                    "byJ": byj, "share": True, "roll": 1, "units": ["share", "number"], "colours": THEORY_COL, "labelAll": False, "pick": True}
        keep = ["Institutional theory", "Internalization and transaction costs", "Eclectic paradigm (OLI)", "Uppsala model and psychic distance",
                "Knowledge-based view and learning", "Network theory and social capital", "Stakeholder theory and legitimacy", "Resource-based view",
                "Dynamic capabilities", "Agency theory", "Cultural dimensions (Hofstede, GLOBE)", "Liability of foreignness"]
        if name == "theories":
            ser = {k: roll(byt[k]) for k in keep}
            other = Counter()
            for k in names:
                if k not in keep: other.update(byt[k])
            ser["Other theories"] = roll(other)
            cols = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#2F6DB5", "#86BCB6", "#D37295", "#C9CECB"]
            return {"kind": "stack", "x": yrs, "series": ser, "colours": cols, "pct": True, "tall": True}
        # theory by area, 2005 to 2024
        reg_of = {r["work_id"]: r["region"] for r in L}
        at = Counter(); atc = defaultdict(Counter)
        for w, pp in papers.items():
            if w not in reg_of or not 2005 <= pp["year"] <= 2024: continue
            k = reg_of[w]; at[k] += 1
            for t in pt.get(w, []): atc[names[t]][k] += 1
        cols_k = [a["k"] for a in areas_h]
        return {"kind": "heat", "rows": keep, "cols": [REGION_NAME[k] for k in cols_k],
                "values": [[round(atc[t][k] / at[k], 4) if at[k] else None for k in cols_k] for t in keep],
                "n": [at[k] for k in cols_k], "colLinks": [f"/areas/{slug(REGION_NAME[k])}/" for k in cols_k],
                "colColours": [REGION_COL[k] for k in cols_k]}
    if name == "theory_any_old":
        return {"kind": "bars", "x": [str(w) for w in TH["windows"]], "series": {"Names a theory": TH["any"]}, "colour": "#6a4ce2"}
    if name == "theories_old":
        return {"kind": "lines", "x": TH["windows"][3:], "series": {k: v[3:] for k, v in TH["share"].items()}, "names": {}, "fmt": "pct", "window": True, "labelAll": False}
    if name == "dumbbell":
        srt = sorted(LC["topics"].values(), key=lambda d: d["change"])
        rows = [dict(label=d["label"], early=d["early"], late=d["late"], kind="fall") for d in srt[:6]] + \
               [dict(label=d["label"], early=d["early"], late=d["late"], kind="rise") for d in srt[::-1][:6]]
        return {"kind": "dumbbell", "rows": rows}
    if name == "chord":
        k_reg = [r["region"] for r in L]
        nr = len(REGION_COL); M = [[0] * nr for _ in range(nr)]
        o, e = map_files["cites"]["o"], map_files["cites"]["e"]
        for s in range(n_map):
            for t in e[o[s]:o[s + 1]]:
                if t < n_map: M[k_reg[s]][k_reg[t]] += 1
        order = [a["k"] for a in areas_h]
        return {"kind": "bipartite", "names": [REGION_NAME[k] for k in order], "colours": [REGION_COL[k] for k in order],
                "matrix": [[M[a][b_] for b_ in order] for a in order]}
    if name == "topicstack":
        import colorsys
        ser, cols, links = {}, [], []
        for a in areas_h:
            tops = [t for t in topics_h if t["k"] == a["k"]]
            r_, g_, b_ = (int(a["colour"][i:i + 2], 16) / 255 for i in (1, 3, 5))
            hh, ll, ss = colorsys.rgb_to_hls(r_, g_, b_)
            for j, t in enumerate(tops):
                l2 = min(0.85, max(0.3, ll + (j - (len(tops) - 1) / 2) * (0.38 / max(len(tops), 2))))
                rr, gg, bb = colorsys.hls_to_rgb(hh, l2, ss)
                ser[t["label"]] = t["counts"]; cols.append("#%02x%02x%02x" % (round(rr * 255), round(gg * 255), round(bb * 255)))
                links.append(f"/themes/{t['slug']}/")
        byj = {}
        for r in L:
            pp = papers[r["work_id"]]
            if pp["year"] in YEARS:
                d = byj.setdefault(pp["journal"], {"tot": [0] * len(YEARS), "s": {k: [0] * len(YEARS) for k in ser}})
                d["s"][topics_out[r["topic"]]["label"]][YEARS.index(pp["year"])] += 1
        return {"kind": "stack", "x": YEARS, "series": ser, "normalize": True, "colours": cols, "links": links, "tall": True,
                "areas": [[a["label"], a["colour"]] for a in areas_h], "byJ": byj, "units": ["share", "number"]}
    if name == "diverge":
        t_by_label = {t["label"]: t for t in topics_out}
        srt = sorted(LC["topics"].values(), key=lambda d: d["change"])
        pick = srt[:10] + srt[::-1][:10][::-1]
        rows = [{"label": d["label"], "early": d["early"], "late": d["late"], "change": d["change"],
                 "colour": REGION_COL[t_by_label[d["label"]]["region"]], "area": REGION_NAME[t_by_label[d["label"]]["region"]],
                 "link": f"/themes/{t_by_label[d['label']]['slug']}/"} for d in pick]
        used = sorted({t_by_label[d["label"]]["region"] for d in pick})
        ys = list(range(1975, 2025))
        by_year = {"years": ys, "tot": [yr_tot[y] for y in ys],
                   "topics": [{"label": t["label"], "colour": REGION_COL[t["region"]], "area": REGION_NAME[t["region"]], "link": f"/themes/{t['slug']}/",
                               "c": [yr_top[k][y] for y in ys]} for k, t in enumerate(topics_out)]}
        return {"kind": "diverge", "rows": rows, "p0": "1995 to 2004", "p1": "2015 to 2024", "legend": [[REGION_NAME[k], REGION_COL[k]] for k in range(len(REGION_COL))],
                "byYear": by_year, "a": [1995, 2004], "b": [2015, 2024]}
    if name == "outside":
        rows = sorted(OUTJ, key=lambda j: -(OUTS[j][-1] or 0))
        return {"kind": "heat", "rows": [journals[j]["name"] for j in rows], "cols": [f"{w} to {w + 4}" for w in OUTW],
                "values": [OUTS[j] for j in rows], "counts": [[_oi[j][w] for w in OUTW] for j in rows], "units": ["share", "number"],
                "tip": "{v} of its papers in {col} are IB papers ({n} IB papers)"}
    if name == "canon":
        used = sorted({c["area"] for c in CANON})
        return {"kind": "ranked", "rows": [dict(c, colour=REGION_COL[c["area"]]) for c in CANON], "y0": _cy0, "y1": _cyrs[-1],
                "legend": [[REGION_NAME[k], REGION_COL[k]] for k in used]}
    if name == "geo":
        ser = {c: [round(sum(GEOJ[j]["s"][c][k] for j in JLIST), 2) for k in range(len(GEOW))] for c in CONTS}
        return {"kind": "stack", "x": GEOW, "series": ser, "normalize": True,
                "colours": ["#4E79A7", "#59A14F", "#E15759", "#F28E2B", "#B07AA1", "#EDC948"], "byJ": GEOJ, "smooth": 1, "units": ["share", "number"]}
    if name == "worldmap":
        import pycountry as _pc
        ys = list(range(1980, GR["partial_year"]))
        win = lambda y: [z for z in range(y - 2, y + 3) if z < GR["partial_year"]]
        tot = Counter()
        for c, by in CTRY_Y.items():
            for y, v in by.items(): tot[y] += v
        CC = {"North America": "#4E79A7", "Europe": "#59A14F", "Asia": "#E15759", "Oceania": "#F28E2B", "Latin America": "#B07AA1", "Africa": "#C99A12"}
        SMALL = {"HK": (22.32, 114.17), "MO": (22.19, 113.54), "SG": (1.35, 103.82), "BH": (26.07, 50.55), "MT": (35.9, 14.45), "MU": (-20.3, 57.6),
                 "QA": (25.3, 51.2), "LU": (49.8, 6.1), "CY": (35.1, 33.4), "BN": (4.5, 114.7), "MV": (3.2, 73.2), "BB": (13.2, -59.5), "TT": (10.5, -61.3)}
        rows = []
        for c, by in CTRY_Y.items():
            if not c or sum(by.values()) < 1: continue
            s = [sum(by[z] for z in win(y)) / max(1e-9, sum(tot[z] for z in win(y))) for y in ys]
            n = [sum(by[z] for z in win(y)) / len(win(y)) for y in ys]
            rec = _pc.countries.get(alpha_2=c)
            rows.append({"iso": c, "label": cname(c), "cont": continent(c), "colour": CC.get(continent(c), "#888"),
                         "num": rec.numeric if rec else None, "ll": SMALL.get(c), "share": [round(v, 5) for v in s], "n": [round(v, 2) for v in n]})
        rows.sort(key=lambda r: -max(r["share"]))
        return {"kind": "bubblemap", "x": ys, "rows": rows, "legend": [[k, v] for k, v in CC.items()]}
    if name == "countries":
        ys = list(range(1995, GR["partial_year"]))
        tot = Counter()
        for c, by in CTRY_Y.items():
            for y, v in by.items(): tot[y] += v
        win = lambda y: [z for z in range(y - 2, y + 3) if z < GR["partial_year"]]
        rl = lambda by, y: sum(by[z] for z in win(y))
        share = {c: [rl(by, y) / rl(tot, y) for y in ys] for c, by in CTRY_Y.items()}
        num = {c: [rl(by, y) / len(win(y)) for y in ys] for c, by in CTRY_Y.items()}
        rank = {c: [None] * len(ys) for c in share}
        for i, y in enumerate(ys):
            for r, c in enumerate(sorted(share, key=lambda c: -share[c][i])): rank[c][i] = r + 1
        TOP = 10
        keep = [c for c in share if min(rank[c]) <= TOP]
        keep.sort(key=lambda c: rank[c][-1])
        CC = {"North America": "#4E79A7", "Europe": "#59A14F", "Asia": "#E15759", "Oceania": "#F28E2B", "Latin America": "#B07AA1", "Africa": "#C99A12"}
        rows = [{"label": cname(c), "cont": continent(c), "colour": CC.get(continent(c), "#888"), "rank": rank[c],
                 "share": [round(v, 4) for v in share[c]], "n": [round(v, 1) for v in num[c]]} for c in keep]
        return {"kind": "multiples", "x": ys, "rows": rows, "units": ["share", "number"], "legend": [[k, v] for k, v in CC.items() if k != "Africa"]}
    if name == "insts":
        per = {}
        for p in PER:
            tot = sum(INST[p].values())
            per[p] = [{"label": i, "v": round(v / tot, 5), "n": round(v, 1)} for i, v in INST[p].most_common(15)]
        return {"kind": "rankbars", "periods": per, "order": list(PER)}
    if name == "meth_design":
        return {"kind": "stack", "x": MD["design"]["x"], "series": MD["design"]["series"], "normalize": True, "tall": True,
                "colours": ["#4E79A7", "#F28E2B", "#EDC948", "#B07AA1", "#76B7B2", "#E15759", "#59A14F", "#BAB0AC"]}
    if name == "meth_data":
        return {"kind": "lines", "x": MD["data"]["x"], "series": MD["data"]["series"], "names": {}, "fmt": "pct", "tickEvery": 5, "labelAll": False}
    if name == "meth_where":
        W_ = MD["where"]; ser = {cname(c): W_["series"][c] for c in W_["codes"]}; ser["Other countries"] = W_["series"]["_other"]
        return {"kind": "stack", "x": W_["x"], "series": ser, "normalize": True, "tall": True,
                "colours": ["#4E79A7", "#E15759", "#F28E2B", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#2F6DB5", "#86BCB6", "#D37295", "#C9CECB"]}
    if name == "meth_multi":
        M_ = MD["multi"]
        return {"kind": "lines", "x": M_["x"], "series": {"One country": M_["single"], "Two or more countries": M_["multi"], "China only": M_["china"]},
                "names": {}, "fmt": "pct", "tickEvery": 5}
    if name == "meth_ident":
        I_ = MD["ident"]; order = sorted(range(len(I_["names"])), key=lambda j: -I_["share"][j][-1])
        return {"kind": "heat", "rows": [I_["names"][j] for j in order], "cols": I_["windows"],
                "values": [[round(v, 4) for v in I_["share"][j]] for j in order], "counts": [I_["counts"][j] for j in order], "units": ["share", "number"],
                "tip": "{v} of quantitative papers in {col} name this method ({n} papers)"}
    if name == "meth_ident_area":
        I_ = MD["ident"]; A_ = MD["ident_area"]; ks = [k for k in range(len(REGION_COL)) if str(k) in A_ and A_[str(k)]["n"] >= 30]
        order = sorted(range(len(I_["names"])), key=lambda j: -sum(A_[str(k)]["c"][j] for k in ks))
        return {"kind": "heat", "rows": [I_["names"][j] for j in order], "cols": [REGION_NAME[k] for k in ks],
                "values": [[round(A_[str(k)]["c"][j] / A_[str(k)]["n"], 4) for k in ks] for j in order], "n": [A_[str(k)]["n"] for k in ks],
                "colLinks": [f"/areas/{slug(REGION_NAME[k])}/" for k in ks], "colColours": [REGION_COL[k] for k in ks]}
    if name == "collab":
        ser = {c: [sum(COLJ[j]["s"][c][k] for j in JLIST) for k in range(len(YRS))] for c in COLT}
        return {"kind": "stack", "x": YRS, "series": ser, "normalize": True, "colours": ["#BAB0AC", "#76B7B2", "#4E79A7", "#F28E2B"],
                "byJ": COLJ, "smooth": 1, "units": ["share", "number"]}

# ---- explore pages
render("explore_map.html", "explore/map/index.html", page="map")
# topic lifecycles: stage of each topic, its share in each five-year window, and counts by journal for the journal filter
_LW = LC["windows"]; _tl = {t["label"]: k for k, t in enumerate(topics_out)}
def _stage(d):
    s, e, l = d["share"], d["early"], d["late"]; pk = max(range(len(s)), key=lambda i: s[i])
    if l >= 1.25 * e and _LW[pk] >= 2015: return "rising"
    if l <= 0.75 * e: return "falling"
    if _LW[pk] <= 2010 and s[-1] <= 0.8 * s[pk]: return "peaked"
    return "steady"
_lcj = {}
for r in L:
    p = papers[r["work_id"]]; y = p["year"]
    if y < _LW[0] or y > _LW[-1] + 4: continue
    k = (y - _LW[0]) // 5
    jd = _lcj.setdefault(p["journal"], {"tot": [0] * len(_LW), "s": {str(t): [0] * len(_LW) for t in range(len(topics_out))}})
    jd["tot"][k] += 1; jd["s"][str(r["topic"])][k] += 1
lc_topics = []
for t, d in LC["topics"].items():
    k = _tl[d["label"]]; s = d["share"]; pk = max(range(len(s)), key=lambda i: s[i])
    lc_topics.append({"id": str(k), "label": d["label"], "slug": slug(d["label"]), "colour": topics_out[k]["colour"],
                      "area": REGION_NAME[topics_out[k]["region"]], "region": topics_out[k]["region"], "share": s, "n": d.get("n"),
                      "early": d["early"], "late": d["late"], "change": d["change"], "stage": _stage(d), "peak": _LW[pk]})
_rn = Counter(r["region"] for r in L); _ro = sorted(_rn, key=lambda k: -_rn[k])
lc_topics.sort(key=lambda x: (_ro.index(x["region"]), -x["late"]))
render("explore_topics.html", "explore/topics/index.html", page="topics", w0=_LW[0], w1=_LW[-1] + 4,
       lcdata=json.dumps({"windows": _LW, "topics": lc_topics, "byJ": _lcj, "jn": {j: journals[j]["name"] for j in journals},
                          "jg": JGROUPS, "areas": [[REGION_NAME[k], REGION_COL[k]] for k in _ro],
                          "initial": [x["id"] for x in lc_topics if x["label"] in ("International joint ventures", "Nonmarket and political strategy")]},
                         ensure_ascii=False, separators=(",", ":")),
       stages=Counter(x["stage"] for x in lc_topics))
IBJ = ["JIBS", "JWB", "IBR", "MIR", "JIM", "GSJ", "JIBP"]
mx = max(max(JO["journals"][j]["mix"]) for j in IBJ)
def cell(v):
    t = v / mx; bg = f"rgba(31,78,121,{0.06 + 0.84 * t:.2f})"
    return {"bg": bg, "fg": "#fff" if t > 0.5 else "#17212B", "txt": P(v)}
heat = [{"area": a, "cells": [cell(JO["journals"][j]["mix"][i]) for j in IBJ]} for i, a in enumerate(JO["areas"])]
heat.sort(key=lambda r: -sum(float(c["txt"][:-1]) for c in r["cells"]))
# citation network between the 50 topics, placed where the topics sit on the map
if map_files:
    _tk = [r["topic"] for r in L]; _nt = len(topics_out); TM = [[0] * _nt for _ in range(_nt)]
    _o, _e = map_files["cites"]["o"], map_files["cites"]["e"]
    _tyr = [[defaultdict(int) for _ in range(_nt)] for _ in range(_nt)]
    for _s in range(n_map):
        for _t in _e[_o[_s]:_o[_s + 1]]:
            if _t < n_map: TM[_tk[_s]][_tk[_t]] += 1
    render("explore_citations.html", "explore/citations/index.html", page="citations",
           cdata=json.dumps({"topics": [{"label": t["label"], "slug": t["slug"], "x": t["cx"], "y": t["cy"], "colour": t["colour"],
                                         "area": REGION_NAME[t["region"]], "n": sum(1 for r in L if r["topic"] == k)} for k, t in enumerate(topics_out)],
                             "m": TM, "areas": [[REGION_NAME[k], REGION_COL[k]] for k in range(len(REGION_COL))]}, ensure_ascii=False, separators=(",", ":")),
           total=f"{sum(map(sum, TM)):,}")
# journal comparison and citation flow pages were retired: their content is in the chapters
if False:
    render("explore_journals.html", "explore/journals/index.html", page="journals", jcols=IBJ, heat=heat,
           jdata=json.dumps({"windows": JO["windows"], "journals": {j: {"sim_smj": JO["journals"][j]["sim_smj"]} for j in IBJ}, "initial": ["JIBS", "IBR", "GSJ"]}),
           facts=[{"name": journals[j]["name"], "n": f"{JO['journals'][j]['n']:,}", "first": JO["journals"][j]["first"], "cites": JO["journals"][j]["median_cites"]} for j in IBJ])
    cover = sum(CI["refs_in_corpus"]) / sum(CI["refs_all"])
    render("explore_citations.html", "explore/citations/index.html", page="citations", cover=P(cover),
           cdata=json.dumps({"windows": CI["windows"][1:], "cats": CI["cats"], "share": {c: v[1:] for c, v in cs.items()}, "smj_to_ib": CI["smj_to_ib"][1:]}))
# ---- map group summaries (areas and topics) for hover and click on the map
PT = ld("paper_theories.json")
cites = {}
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in papers: cites[w["work_id"]] = (w["cited_by_count"], [merge.get(a.get("author_id"), a.get("author_id")) for a in w["authors"]])
dir_set = {sc["id"] for sc in scholars}
wins5 = LC["windows"]
def summarize(wids, label, extra=None):
    n = len(wids)
    bywin = Counter(); jc = Counter(); ac = Counter(); tc = Counter()
    for w in wids:
        p_ = papers[w]; y = p_["year"]
        if wins5[0] <= y <= wins5[-1] + 4: bywin[(y - wins5[0]) // 5] += 1
        jc[p_["journal"]] += 1
        for a in set(x for x in cites[w][1] if x): ac[a] += 1
        for t in PT["papers"].get(w, []): tc[t] += 1
    tot_w = [sum(v[i] for v in tot_by_win.values()) for i in range(len(wins5))]
    top = sorted(wids, key=lambda w: -cites[w][0])[:5]
    out = {"label": label, "n": n,
           "trend": [round(bywin[i] / tot_w[i], 4) if tot_w[i] >= 50 else None for i in range(len(wins5))],
           "papers": [[papers[w]["title"], papers[w]["authors"], journals[papers[w]["journal"]]["name"], papers[w]["year"], papers[w]["doi"], cites[w][0]] for w in top],
           "authors": [[authors[a]["name"], a if a in dir_set else None, c] for a, c in ac.most_common(6) if a in authors],
           "journals": [[j, c] for j, c in jc.most_common(5)],
           "theories": [[PT["names"][t], round(c / n, 3)] for t, c in tc.most_common(4)]}
    if extra: out.update(extra)
    return out
from collections import Counter
tot_by_win = defaultdict(lambda: [0] * len(wins5))
for r in L:
    y = papers[r["work_id"]]["year"]
    if wins5[0] <= y <= wins5[-1] + 4: tot_by_win["all"][(y - wins5[0]) // 5] += 1
by_t = defaultdict(list); by_r = defaultdict(list)
for r in L:
    by_t[r["topic"]].append(r["work_id"]); by_r[r["region"]].append(r["work_id"])
groups = {"windows": wins5,
          "topics": [summarize(by_t[t], topics_out[t]["label"], {"slug": topics_out[t]["slug"], "region": topics_out[t]["region"]}) for t in range(len(topics_out))],
          "regions": [summarize(by_r[k], (labels.get("regions") or {}).get(str(k)),
                                {"topics": sorted([[topics_out[t]["label"], topics_out[t]["slug"], len(by_t[t])] for t in range(len(topics_out)) if topics_out[t]["region"] == k], key=lambda x: -x[2])})
                      for k in range(len(by_r))]}
(OUT / "static" / "map" / "groups.json").write_text(json.dumps(groups, ensure_ascii=False, separators=(",", ":")))

# ---- yearly series by area and topic (home page and area pages)
YEARS = list(range(1980, 2026))
yr_tot = Counter(); yr_area = defaultdict(Counter); yr_top = defaultdict(Counter)
for r in L:
    y = papers[r["work_id"]]["year"]
    if 1980 <= y <= 2025:
        yr_tot[y] += 1; yr_area[r["region"]][y] += 1; yr_top[r["topic"]][y] += 1
area_names = [(labels.get("regions") or {}).get(str(k)) for k in range(len(by_r))]
w_last = [k for k, w in enumerate(wins5) if w == 2020][0]
for rp in regions_pg:
    k = rp["k"]; gd = groups["regions"][k]
    gd = dict(gd, topic_rows=rp["topics"], share_now=P(gd["trend"][w_last]) if gd["trend"][w_last] is not None else "")
    share = [round(yr_area[k][y] / yr_tot[y], 4) if yr_tot[y] >= 30 else None for y in YEARS]
    render("area.html", f"areas/{rp['slug']}/index.html", page="themes", g=gd, w0=wins[first], w1=wins[last] + 4,
           adata=json.dumps({"label": gd["label"], "years": YEARS, "share": share}))
# ---- home page story data
order_k = sorted(range(len(by_r)), key=lambda k: -len(by_r[k]))
reg_col = labels.get("region_colours")
def ycounts(cnt): return [cnt[y] for y in YEARS]
def trend_of(k):
    e = sum(yr_area[k][y] for y in range(1995, 2005)) / max(1, sum(yr_tot[y] for y in range(1995, 2005)))
    l_ = sum(yr_area[k][y] for y in range(2015, 2025)) / max(1, sum(yr_tot[y] for y in range(2015, 2025)))
    return (l_ - e) / e if e else 1.0
areas_h = [{"k": k, "label": area_names[k], "slug": slug(area_names[k]), "colour": reg_col[k], "n": len(by_r[k]),
            "counts": ycounts(yr_area[k]), "trend": round(trend_of(k), 3)} for k in order_k]
topics_h = [{"k": topics_out[t]["region"], "label": topics_out[t]["label"], "slug": topics_out[t]["slug"], "counts": ycounts(yr_top[t])}
            for k in order_k for t in sorted((t for t in range(len(topics_out)) if topics_out[t]["region"] == k), key=lambda t: -len(by_t[t]))]
max_share = max(yr_area[k][y] / yr_tot[y] for k in range(len(by_r)) for y in YEARS if yr_tot[y] >= 30)
homedata = {"years": YEARS, "total": [yr_tot[y] for y in YEARS], "areas": areas_h, "topics": topics_h,
            "max_share": round(max_share * 1.05, 4), "max_count": max(max(a["counts"]) for a in areas_h)}
cum = lambda y: sum(1 for r in L if papers[r["work_id"]]["year"] <= y)
A = {a["label"]: a for a in areas_h}
def sh(lbl, y0, y1):
    k = A[lbl]["k"]; return P(sum(yr_area[k][y] for y in range(y0, y1 + 1)) / max(1, sum(yr_tot[y] for y in range(y0, y1 + 1))))
_ind_all = Counter(map_files["cites"]["e"])
_top = [k for k, _ in _ind_all.most_common(50) if k < n_map][:5]
_lab = lambda k: CANON_LABEL(k)
map_steps = [
 {"mode": "all", "i": -1, "text": f"Each coloured dot is one of {n_map:,} IB papers, placed by the text of its title and abstract; papers close together study similar things. Colours mark the ten broad areas and size shows how often IB papers cite it. Hollow circles are {len(EXT):,} books and papers elsewhere that at least 20 IB papers cite, placed among the papers that cite them. The faint lines are the {len(map_files['cites']['e']):,} citations."},
 {"mode": "grow", "i": -1, "text": "Now the history plays from 1970. Each new paper lights up its citations to earlier IB work; dots grow as they are cited. Use the button above to pause or replay."},
 {"mode": "focus", "i": _top[0], "text": f"The most cited paper is {_lab(_top[0])}: {_ind_all[_top[0]]:,} IB papers cite it (orange lines), from every part of the map."},
 {"mode": "focus", "i": _top[1], "text": f"The second most cited is {_lab(_top[1])}, cited by {_ind_all[_top[1]]:,} IB papers."},
 {"mode": "all", "i": -1, "text": "Hover over any dot to see its citations; click it to see the paper and open it in the <a href=\"/explore/map/\">full map</a>, where you can zoom and search."},
]
card_steps = [
 {"hl": [], "text": "Each card shows one area's share of all IB papers each year; the dot marks its peak. Arrows compare 1995 to 2004 with 2015 to 2024. Click a card to open the area."},
 {"hl": ["Institutions, politics and governance", "Sustainability and CSR"], "text": f"Institutions, politics and governance grew from {sh('Institutions, politics and governance', 1995, 2004)} of IB papers in 1995 to 2004 to {sh('Institutions, politics and governance', 2015, 2024)} in 2015 to 2024. Sustainability and CSR grew from {sh('Sustainability and CSR', 1995, 2004)} to {sh('Sustainability and CSR', 2015, 2024)}."},
 {"hl": ["International finance and investment", "Trade and development"], "text": f"International finance and investment, and trade and development, had larger shares in the early years: together {P((sum(yr_area[A['International finance and investment']['k']][y] + yr_area[A['Trade and development']['k']][y] for y in range(1980, 1990))) / max(1, sum(yr_tot[y] for y in range(1980, 1990))))} of IB papers in the 1980s."},
 {"hl": ["Culture and people"], "text": f"Culture and people peaked in the 1990s and accounts for {sh('Culture and people', 2015, 2024)} of IB papers in 2015 to 2024."},
 {"hl": ["Internationalization and MNE strategy"], "text": f"Internationalization and the multinational firm is the largest area throughout: {sh('Internationalization and MNE strategy', 2015, 2024)} of IB papers in 2015 to 2024."},
]
render("home.html", "index.html", page="home", homedata=json.dumps(homedata, separators=(",", ":")), map_steps=map_steps, card_steps=card_steps)
render("scholars.html", "scholars/index.html", page="scholars")
for sc in scholars:
    render("scholar.html", f"scholars/{sc['id']}/index.html", page="scholars", a=sc)
rob = json.load(open(D / "robustness.json")) if (D / "robustness.json").exists() else {}
rob["n_keywords"] = len(rob.get("keywords", []))
rob["n_vote"] = f"{sum(1 for p in papers.values() if journals[p['journal']]['group'] not in IB_GROUPS):,}"
jibs_table = ""
if True:
    from chart_svg import drift_table
    jibs_table = drift_table(DR["windows"], {k: DR["similarity_jibs_only"][k] for k in ["SMJ", "AER", "JM", "JF", "JAP"]})
# papers near the boundary, for the Method page: well-cited papers in the other journals just above and just below the vote
from ibdef import has_ib_term as _hit, AI_REVIEW as _AIR0, MANUAL_IN as _MIN0, is_ib as _is_ib0
_bnd = {"in": [], "out_vote": [], "out_term": [], "clear_in": [], "clear_out": [], "read_in": []}
for _w in _corpus:
    if _w["work_id"] in EXCLUDE or journals[_w["journal"]]["group"] in IB_GROUPS: continue
    _v = (scores.get(_w["work_id"]) or {}).get("ib_vote")
    if _v is None: continue
    _t = _hit(_w["title"], _w.get("abstract")); _c = _w.get("cited_by_count") or 0
    _rec = {"title": _w["title"], "journal": journals[_w["journal"]]["name"], "year": _w["year"], "doi": _w["doi"], "vote": _v, "c": _c,
            "authors": ", ".join(_name_fix.get(a.get("author_id"), a["name"]) for a in _w["authors"][:3]) + (" et al." if len(_w["authors"]) > 3 else "")}
    _rec["read"] = {True: "read: IB", False: "read: not IB"}.get(_AIR0.get(_w["work_id"]), "")
    _fin = _is_ib0(_w, scores.get(_w["work_id"]))
    if _w["work_id"] in _MIN0: _rec["read"] = "read: IB"
    if _fin and (_w["work_id"] in _AIR0 or _w["work_id"] in _MIN0): _bnd["read_in"].append(_rec)
    elif 0.5 <= _v <= 0.55 and _t and _fin: _bnd["in"].append(_rec)
    elif 0.4 <= _v < 0.5 and _t and not _fin: _bnd["out_vote"].append(_rec)
    elif _v >= 0.6 and not _t and not _fin: _bnd["out_term"].append(_rec)
    elif _v >= 0.95 and _t and _fin: _bnd["clear_in"].append(_rec)
for _k in _bnd: _bnd[_k] = sorted(_bnd[_k], key=lambda r: -r["c"])[:4]
# the boundary review: every paper that was read, with the verdict and the reason (published as a CSV)
import csv as _csv, io as _io
from ibdef import AI_REVIEW as _AIR, MANUAL_IN as _MIN
_air = json.load(open(D / "ai_review.json")) if (D / "ai_review.json").exists() else {}
_cw = {w["work_id"]: w for w in _corpus}
_rev = {"n": len(_air), "groups": []}
for _g in ["vote 0.40 to 0.49 with an IB term", "vote 0.30 to 0.39 with an IB term", "vote of at least 0.5 without an IB term", "no abstract; IB term in title"]:
    _vs = [v for v in _air.values() if v["group"] == _g]
    _rev["groups"].append({"label": _g, "n": len(_vs), "yes": sum(v["ib"] for v in _vs)})
_rev["yes"] = sum(v["ib"] for v in _air.values())
_buf = _io.StringIO(); _cwr = _csv.writer(_buf)
_cwr.writerow(["openalex_id", "journal", "year", "title", "doi", "group", "counts_as_ib", "confidence", "reason"])
for _id, _v in sorted(_air.items(), key=lambda kv: (_cw[kv[0]]["journal"], _cw[kv[0]]["year"])):
    _w = _cw[_id]
    _cwr.writerow([_id, journals[_w["journal"]]["name"], _w["year"], _w["title"], _w["doi"] or "", _v["group"], "yes" if _v["ib"] else "no", _v["confidence"], _v["reason"]])
(OUT / "static" / "data").mkdir(parents=True, exist_ok=True)
(OUT / "static" / "data" / "ib_boundary_review.csv").write_text(_buf.getvalue())
_crit = (D / "review" / "criteria.md").read_text() if (D / "review" / "criteria.md").exists() else ""
_cin, _cout, _cur = [], [], None
for _l in _crit.splitlines():
    if _l.startswith("Count as IB"): _cur = _cin
    elif _l.startswith("Do not count"): _cur = _cout
    elif _l.startswith("- ") and _cur is not None: _cur.append(_l[2:].rstrip(";."))
    elif _l.strip() and not _l.startswith("- "): _cur = None if _l.startswith(("When", "Output")) else _cur
_rev["criteria"], _rev["criteria_out"] = _cin, _cout
_man = json.load(open(D / "manual_ib.json")) if (D / "manual_ib.json").exists() else {"include": []}
_rev["manual"] = [{"title": _cw[r[0]]["title"], "journal": journals[_cw[r[0]]["journal"]]["name"], "year": _cw[r[0]]["year"], "doi": _cw[r[0]]["doi"],
                   "reason": r[1] if len(r) > 1 else ""} for r in _man.get("include", []) if r[0] in _cw]
render("method.html", "about/index.html", page="about", boundary=_bnd, review=_rev, theories=TH["patterns"], journals=jt, decades=decades, coverage=coverage,
       rob=rob, jibs_table=jibs_table, n_other_journals=len(journals) - 7, n_search_terms=f"{len(json.load(open(OUT / "static" / "home" / "search.json"))["vocab"]):,}" if (OUT / "static" / "home" / "search.json").exists() else "several thousand")
(OUT / "static" / "scholars.json").write_text(json.dumps(
    {"ib": [k for k, j in enumerate(SJ) if journals[j]["group"] in IB_GROUPS],
     "rows": [[s["id"], s["name"], s["inst"] or "", s["n_ib"], s["first_year"], s["last_year"], s["ib_share"],
               [SJ.index(p["jcode"]) * 10000 + p["year"] for p in s["papers"]], s["sortkey"]] for s in scholars]},
    ensure_ascii=False, separators=(",", ":")))
# ---- static sections: theory cards (trend, share now, the three papers IB research cites most among those using it)
def theory_cards():
    PTn = ld("paper_theories.json"); names = PTn["names"]; pt = PTn["papers"]
    ind = Counter(map_files["cites"]["e"]); kidx = {r["work_id"]: k for k, r in enumerate(L)}
    yrs = list(range(1985, GR["partial_year"])); tot = Counter(); byt = defaultdict(Counter); users = defaultdict(list)
    for w, pp in papers.items():
        if pp["year"] in yrs: tot[pp["year"]] += 1
        for t in pt.get(w, []):
            if pp["year"] in yrs: byt[names[t]][pp["year"]] += 1
            users[names[t]].append(w)
    def roll(cnt):
        return [sum(cnt[z] for z in (y - 1, y, y + 1) if z in yrs) / max(1, sum(tot[z] for z in (y - 1, y, y + 1) if z in yrs)) for y in yrs]
    mx = max(max(roll(byt[n])) for n in names)
    out = []
    for n in sorted(names, key=lambda n: -sum(byt[n][y] for y in range(2015, 2025))):
        tc = THEORY_COL.get(n, "#4E79A7")
        s = roll(byt[n]); now = sum(byt[n][y] for y in range(2020, 2025)) / max(1, sum(tot[y] for y in range(2020, 2025)))
        pk = yrs[max(range(len(s)), key=lambda i: s[i])]
        pts = " ".join(f"{i * 300 / (len(yrs) - 1):.1f},{70 - v / mx * 62:.1f}" for i, v in enumerate(s))
        svgp = (f'<svg class="tspark" viewBox="0 0 300 84" role="img" aria-label="Share of IB papers using {n}, {yrs[0]} to {yrs[-1]}">'
                f'<polygon points="0,70 {pts} 300,70" fill="{tc}" opacity=".18"/><polyline points="{pts}" fill="none" stroke="{tc}" stroke-width="2"/>'
                f'<line x1="0" x2="300" y1="70.5" y2="70.5" stroke="#C9CECB"/><text x="0" y="82" font-size="10" fill="#5B6670">{yrs[0]}</text>'
                f'<text x="300" y="82" font-size="10" text-anchor="end" fill="#5B6670">{yrs[-1]}</text></svg>')
        top = sorted(users[n], key=lambda w: -ind[kidx[w]] if w in kidx else 0)[:3]
        lis = "".join(f'<li><a href="{_esc(papers[w]["doi"] or "#")}">{_esc(papers[w]["title"])}</a><br><span class="meta">{author_links(papers[w])}. '
                      f'<i>{_esc(journals[papers[w]["journal"]]["name"])}</i>, {papers[w]["year"]}. Cited by {ind[kidx[w]] if w in kidx else 0:,} IB papers.</span></li>'
                      for w in top)
        out.append(f'<article class="tcard" style="--tc:{tc}"><h3>{_esc(n)}</h3><p class="meta">{P(now, 1)} of IB papers in 2020 to 2024; highest in {pk}. '
                   f'{len(users[n]):,} IB papers use it.</p>{svgp}<p class="meta tl">Most cited by IB research</p><ol>{lis}</ol></article>')
    return ('<p class="note secnote">Each card shows the share of IB papers each year that use the theory (three-year rolling average, '
            'same scale on every card) and the three papers using it that other IB papers cite most.</p><div class="tcards">' + "".join(out) + "</div>")
def inst_table():
    """All institutions, with fractional IB authorship; filtered in the browser by period and journal."""
    _six = {s["id"]: k for k, s in enumerate(scholars)}
    names = sorted({r[0] for r in INST_ROWS}); ix = {n: k for k, n in enumerate(names)}
    jl = list(journals); jx = {j: k for k, j in enumerate(jl)}
    (OUT / "static" / "insts.json").write_text(json.dumps({
        "j": [journals[j]["name"] for j in jl], "ib": [k for k, j in enumerate(jl) if journals[j]["group"] in IB_GROUPS],
        "a": [[REGION_NAME[k], REGION_COL[k]] for k in range(len(REGION_COL))],
        "i": [[n, cname(INST_CTRY[n].most_common(1)[0][0])] for n in names],
        "r": [[ix[n], jx[j], y, a, round(wt, 3)] for n, j, y, a, wt in INST_ROWS],
        # who wrote the institution's IB papers: [institution, scholar, journal, year] for each authorship
        "sn": [[s["id"], s["name"]] for s in scholars],
        "s": [[ix[pi], _six[aid], jx[papers[wid]["journal"]], papers[wid]["year"]]
              for (wid, aid), v in authorship.items() if wid in papers and (pi := v[3]) in ix and aid in _six]},
        ensure_ascii=False, separators=(",", ":")))
    jboxes = "".join(f'<label><input type="checkbox" value="{k}" checked> {_esc(journals[j]["name"])}</label>' for k, j in enumerate(jl))
    return (f'''<div class="itab" id="itab">
  <p class="note secnote">Every institution printed on an IB paper. Each paper counts once, shared equally among its authors, so a
  number of 2.5 means two and a half papers' worth of authorship. The coloured bar shows the areas of the institution's IB papers on the
  map. Sorted by number; click a column heading to sort by it, and click an institution to see its scholars with the most IB papers. A paper counts for
  the institution printed on it, so scholars who have since moved still appear under the institutions where they wrote.</p>
  <div class="finder ui">
    <input type="search" id="iq" placeholder="Search institutions or countries" aria-label="Search institutions or countries">
    <div class="yrange" id="iyr"><span class="yrl">Published <b id="iyrl"></b></span>
      <span class="yrs"><input type="range" id="iy0" aria-label="From year"><input type="range" id="iy1" aria-label="To year"></span></div>
    <details class="jfilter" id="ijr"><summary>Journals: <b id="ijrl">all</b></summary>
      <div class="jpanel"><div class="jquick"><button type="button" data-q="all" aria-pressed="true">All</button><button type="button" data-q="ib">IB journals</button><button type="button" data-q="other">Other journals</button><button type="button" data-q="none">Clear all</button></div>
      {jboxes}</div>
    </details>
    <span class="meta" id="icount" aria-live="polite"></span>
  </div>
  <div class="legend ikey" id="ikey"></div>
  <table class="dir itable"><thead><tr><th><button data-k="name">Institution <span class="sa"></span></button></th>
    <th class="r"><button data-k="n">IB papers <span class="sa"></span></button></th>
    <th class="r"><button data-k="s">Share of IB authorship <span class="sa"></span></button></th>
    <th class="hide-sm">Areas of its IB papers</th></tr></thead><tbody id="irows"></tbody></table>
  <div class="pager ui"><button id="iprev">Previous</button><span class="meta" id="ipg"></span><button id="inext">Next</button></div>
</div><script src="/static/insts.js" defer></script>''')
def coauthor_arcs():
    """Arcs between countries whose researchers wrote an IB paper together, year by year."""
    SMALL = {"HK": (22.32, 114.17), "MO": (22.19, 113.54), "SG": (1.35, 103.82), "BH": (26.07, 50.55), "MT": (35.9, 14.45), "MU": (-20.3, 57.6),
             "QA": (25.3, 51.2), "LU": (49.8, 6.1), "CY": (35.1, 33.4), "BN": (4.5, 114.7), "MV": (3.2, 73.2), "BB": (13.2, -59.5), "TT": (10.5, -61.3)}
    CC = {"North America": "#6FA8DC", "Europe": "#7CC46B", "Asia": "#F2777A", "Oceania": "#F6A04D", "Latin America": "#C79BD8", "Africa": "#E8C14A"}
    allc = {c for d in ARC_Y.values() for c in d["nodes"]}
    ys = sorted(y for y in ARC_Y if 1975 <= y < GR["partial_year"])
    ctry = {}
    for c in allc:
        r = _pyc.countries.get(alpha_2=c)
        ctry[c] = {"num": r.numeric if r else None, "name": cname(c), "ll": SMALL.get(c), "colour": CC.get(continent(c), "#BBBBBB")}
    (OUT / "static" / "arcs.json").write_text(json.dumps({
        "y0": ys[0], "y1": ys[-1], "continents": [[k, v] for k, v in CC.items()], "countries": ctry,
        "years": {y: {"n": ARC_Y[y]["n"], "xb": ARC_Y[y]["xb"], "nodes": dict(ARC_Y[y]["nodes"]),
                      "pairs": [[a, b, n] for (a, b), n in ARC_Y[y]["pairs"].most_common()]} for y in ys}},
        ensure_ascii=False, separators=(",", ":")))
    return '''<figure class="arcsfig" id="arcsfig">
  <div class="arcs-top"><b>Countries and regions linked by co-authored IB papers, year by year</b>
    <span class="arcs-ctl"><button type="button" class="btn small" id="arcplay">Play</button>
    <input type="range" id="arcscrub" aria-label="Year"></span></div>
  <div class="arcs-stage"><canvas id="arccv" aria-label="World map of co-authorship between countries in IB papers, by year"></canvas>
    <div class="arcs-read"><div class="arcs-yr" id="arcyr"></div><p class="arcs-sent" id="arcsent" aria-live="polite"></p></div></div>
  <div class="legend arcs-leg" id="arcleg"></div>
  <figcaption class="note secnote">Each arc joins two countries or regions whose researchers wrote an IB paper together that year, by the institutions
  printed on the paper. Arcs are coloured by the continents at their two ends; arcs from the two previous years fade out behind the current one.
  When two countries or regions are linked for the first time, the arc is drawn brighter and their names appear. Dots are sized by the number
  of IB papers with an author there. Hover over a dot for details.</figcaption>
</figure><script src="/static/vendor/topojson-client.min.js" defer></script><script src="/static/arcs.js" defer></script>'''
_ITAB = inst_table()
render("institutions.html", "institutions/index.html", page="institutions", table=_ITAB)
HTML_SECTIONS = {"theory_cards": theory_cards, "coauthor_arcs": coauthor_arcs,
                 "inst_table": lambda: _ITAB.replace('</div><script src="/static/insts.js"', '<p class="note"><a href="/institutions/">Open the full list of institutions on its own page</a></p></div><script src="/static/insts.js"', 1)}
# chapters are rendered last: some charts use the home page series
for i, c in enumerate(CHAPTERS):
    cc = {"n": i + 1, "title": c["title"], "lede": fill(c["lede"]), "lede_plain": _re.sub("<[^>]+>", "", fill(c["lede"])),
          "stats": [[fill(v), fill(l)] for v, l in c["stats"]], "body": fill(c.get("body", "")) if c.get("body") else None,
          "next": NAV["chapters"][i + 1] if i + 1 < len(CHAPTERS) else None, "prev": NAV["chapters"][i - 1] if i > 0 else None, "sections": []}
    chdata = {}
    for k, sec in enumerate(c["sections"]):
        if sec.get("html"):
            cc["sections"].append({"q": sec.get("q"), "html": HTML_SECTIONS[sec["html"]]()}); continue
        key = f"s{k}"; chdata[key] = chart_cfg(sec["chart"])
        if "byJ" in chdata[key]:
            chdata[key]["jn"] = {j: JNAMES[j] for j in JLIST if j in chdata[key]["byJ"]}; chdata[key]["jg"] = JGROUPS
        cc["sections"].append({"key": key, "q": sec.get("q"), "title": sec["title"], "caption": fill(sec["caption"]),
                               "steps": [{"hl": [fill(h) for h in st.get("hl", [])], "text": fill(st["text"])} for st in sec["steps"]]})
    if c.get("custom") == "events":
        EVC = {"Economic and financial crises": "#E15759", "Trade and economic integration": "#4E79A7", "Reforms, rules and state policy": "#59A14F",
               "Politics and conflict": "#F28E2B", "Disasters and pandemics": "#B07AA1", "Technology": "#76B7B2"}
        y_end = GR["partial_year"]
        def ev_spark(e, col):
            y0 = max(1970, e["year"]); ys = list(range(y0, y_end + 1)); by = {int(k): v for k, v in e["by_year"].items()}
            mx = max(by.values()) if by else 1; bw = 280 / len(ys)
            ib = {int(k): v for k, v in e.get("ids_by_year", {}).items()}
            for v in ib.values(): EVP.update(v)
            # a full-height transparent hit area per year with papers, so thin bars are easy to hover
            bars = "".join(f'<g class="evy" data-y="{y}" data-ids="{" ".join(ib.get(y, []))}" tabindex="0" role="button" aria-label="{y}: {by[y]} paper{"s" if by[y] > 1 else ""}">'
                           f'<rect x="{k * bw:.1f}" y="0" width="{max(bw, 4):.1f}" height="36" fill="transparent"/>'
                           f'<rect class="b" x="{k * bw:.1f}" y="{34 - 30 * by[y] / mx:.1f}" width="{max(1, bw - 1):.1f}" height="{30 * by[y] / mx:.1f}" fill="{col}"/></g>'
                           for k, y in enumerate(ys) if by.get(y))
            return (f'<svg class="evspark" viewBox="0 0 280 48" role="img" aria-label="Papers by year">{bars}<line x1="0" x2="280" y1="34.5" y2="34.5" stroke="#C9CECB"/>'
                    f'<text x="0" y="46" font-size="10" fill="#5B6670">{y0}</text><text x="280" y="46" font-size="10" text-anchor="end" fill="#5B6670">{y_end}</text></svg>')
        evs, EVP = [], set()
        for e in sorted(EV, key=lambda e: (e["year"], e["event"])):
            col = EVC[e["category"]]
            top = [dict(papers[w], journal=journals[papers[w]["journal"]]["name"]) for w in e.get("top", []) if w in papers]
            evs.append(dict(e, colour=col, first=e["first_after"], spark=ev_spark(e, col) if e["n"] else "", top=top))
        evp = {w: [papers[w]["title"], cite_label(papers[w], paren=False), journals[papers[w]["journal"]]["name"], papers[w]["doi"] or ""] for w in EVP if w in papers}
        render("events.html", f"chapters/{c['slug']}/index.html", page="ch-" + c["slug"], c=cc, events=evs, cats=list(EVC.items()), y1=y_end,
               evp=json.dumps(evp, ensure_ascii=False, separators=(",", ":")))
        continue
    render("chapter.html", f"chapters/{c['slug']}/index.html", page="ch-" + c["slug"], c=cc, chdata=json.dumps(chdata, separators=(",", ":")))
json.dump(_reorder_candidates, open(D / "name_order_candidates.json", "w"), ensure_ascii=False)
print(f"built {len(scholars):,} scholar pages; papers {len(papers):,}; mapped {n_map:,}")
