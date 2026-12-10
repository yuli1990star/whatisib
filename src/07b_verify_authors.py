"""Cross-check author identity and affiliation.

Checks, for every author with >=1 IB-journal paper (later: final directory set):
  1. split profiles: several OpenAlex ids share one ORCID -> merge into the id with most papers
  2. possible splits: same normalized name, different ids, shared coauthor -> manual review
  3. parsed vs raw: OpenAlex institution on the latest paper vs the affiliation text printed on it
  4. ORCID: current employment (no end date) vs latest paper affiliation
Writes data/author_checks.jsonl, data/author_merge.json, data/review_possible_splits.csv
"""
import json, re, csv, unicodedata
from collections import defaultdict, Counter
from pathlib import Path
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"

STOP = {"the", "of", "university", "univ", "school", "business", "and", "de", "college",
        "management", "faculty", "department", "dept", "institute", "for", "at", "in"}

def norm(s):
    s = re.sub(r"['\u2019\u2018`]", "", s or "")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)

def core(s):
    return " ".join(t for t in norm(s).split() if t not in STOP)

def similar(a, b):
    """institution a appears in text b (either may be the longer one)"""
    if not a or not b:
        return None
    ca, cb = core(a), core(b)
    if not ca or not cb:
        return fuzz.token_set_ratio(norm(a), norm(b)) >= 85
    return fuzz.partial_token_set_ratio(ca, cb) >= 90 or fuzz.token_set_ratio(ca, cb) >= 85

def compatible(n1, n2):
    t1, t2 = norm(n1).split(), norm(n2).split()
    if len(t1) < 2 or len(t2) < 2 or t1[-1] != t2[-1]:
        return False
    f1, f2 = t1[0], t2[0]
    if not (f1 == f2 or (len(f1) == 1 and f2.startswith(f1)) or (len(f2) == 1 and f1.startswith(f2))):
        return False
    m1, m2 = [x[0] for x in t1[1:-1]], [x[0] for x in t2[1:-1]]
    return not (m1 and m2 and m1[0] != m2[0])

ORG = re.compile(r"universi|school|college|institut|business|academy|centre|center|polytechn|hochschule|ecole|escola|escuela", re.I)

def org_from_raw(raw):
    segs = [x.strip() for x in re.split(r"[,;]", raw or "") if x.strip()]
    for pat in (r"universi|hochschule|polytechn", ORG.pattern):
        hit = [x for x in segs if re.search(pat, x, re.I) and not re.search(r"\d", x)]
        if hit:
            return hit[0][:80]
    plain = [x for x in segs if not re.search(r"\d", x)]
    return plain[0][:80] if plain else None

def name_key(n):
    t = norm(n).split()
    return (t[0][:1] + " " + t[-1]) if len(t) >= 2 else norm(n)

# ---- gather per author from corpus
papers = defaultdict(list)   # aid -> [(year, work_id, insts, raw, coauthor ids)]
names, orcids = {}, {}
for line in open(D / "corpus.jsonl"):
    w = json.loads(line)
    ids = [a["author_id"] for a in w["authors"] if a.get("author_id")]
    for a in w["authors"]:
        aid = a.get("author_id")
        if not aid:
            continue
        names.setdefault(aid, a["name"])
        if a.get("orcid"):
            orcids[aid] = a["orcid"].rsplit("/", 1)[-1]
        papers[aid].append((w["year"], w["work_id"], [i["name"] for i in a.get("institutions") or []],
                            a.get("raw_affiliation"), set(ids) - {aid}, w["group"]))

cands = {aid for aid, ps in papers.items() if any(p[5] in ("ib_anchor", "ib_corpus") for p in ps)}
extra = D / "extra_author_candidates.txt"
if extra.exists():
    cands |= {l.strip() for l in open(extra) if l.strip()}

# ---- 1. merges by shared ORCID
by_orcid = defaultdict(list)
for aid, o in orcids.items():
    by_orcid[o].append(aid)
merge = {}
for o, aids in by_orcid.items():
    if len(aids) > 1:
        keep = max(aids, key=lambda x: len(papers[x]))
        for x in aids:
            if x != keep:
                merge[x] = keep

# ---- 2. possible splits among candidates (same first initial + surname, shared coauthor, no ORCID conflict)
by_key = defaultdict(list)
for aid in papers:
    if aid not in merge:
        by_key[name_key(names[aid])].append(aid)
rows = []
auto_merged = 0
for k, aids in by_key.items():
    if len(aids) < 2 or not any(a in cands for a in aids):
        continue
    for i, a in enumerate(aids):
        for b in aids[i + 1:]:
            if orcids.get(a) and orcids.get(b) and orcids[a] != orcids[b]:
                continue
            ca = set().union(*(p[4] for p in papers[a]))
            cb = set().union(*(p[4] for p in papers[b]))
            shared = len(ca & cb)
            ia = {i for p in papers[a] for i in p[2]}
            ib = {i for p in papers[b] for i in p[2]}
            if not (shared or ia & ib):
                continue
            if compatible(names[a], names[b]) and not (orcids.get(a) and orcids.get(b)):
                small, big = sorted((a, b), key=lambda x: len(papers[x]))
                if small not in merge and big not in merge:
                    merge[small] = big
                    auto_merged += 1
                    continue
            if shared or fuzz.token_sort_ratio(norm(names[a]), norm(names[b])) >= 90:
                rows.append([names[a], a, len(papers[a]), names[b], b, len(papers[b]), shared,
                             "; ".join(sorted(ia & ib))[:120]])
with open(D / "review_possible_splits.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["name_a", "id_a", "papers_a", "name_b", "id_b", "papers_b", "shared_coauthors", "shared_insts"])
    wr.writerows(sorted(rows, key=lambda r: -(r[2] + r[5])))

# manual decisions on possible splits (data/manual_merges.json), then resolve chains
mm = D / "manual_merges.json"
if mm.exists():
    for p in json.load(open(mm))["same_person"]:
        if p["merge"] != p["keep"]:
            merge[p["merge"]] = p["keep"]
def root(x):
    seen = set()
    while x in merge and x not in seen:
        seen.add(x); x = merge[x]
    return x
merge = {k: root(k) for k in merge if root(k) != k}
json.dump(merge, open(D / "author_merge.json", "w"), indent=0)

# ---- 3 + 4. affiliation checks
orc = {}
if (D / "orcid_cache.jsonl").exists():
    for l in open(D / "orcid_cache.jsonl"):
        r = json.loads(l)
        orc[r["orcid"]] = r

# OpenAlex author records: affiliations across ALL works, and OpenAlex's last known institutions
OA = {}
if (D / "oa_authors.jsonl").exists():
    for l in open(D / "oa_authors.jsonl"):
        r = json.loads(l)
        if not r.get("missing"):
            OA[r["id"]] = r
BAD_INST = re.compile(r"\bsystem\b|ministry|government|council|foundation|national bureau", re.I)
def oa_current(aid):
    r = OA.get(aid)
    if not r:
        return None, None
    yrs = {a["name"]: max(a["years"]) for a in r["affiliations"] if a["years"]}
    top = max(yrs.values(), default=None)
    if top and sum(1 for y in yrs.values() if y == top) >= 4:
        return None, "conflated"      # several people merged into one OpenAlex profile: do not trust it
    for name in r["last_known"]:
        if not BAD_INST.search(name) and name in yrs:
            return name, yrs[name]
    good = [(y, n) for n, y in yrs.items() if not BAD_INST.search(n)]
    return (max(good)[1], max(good)[0]) if good else (None, None)

stats = Counter()
with open(D / "author_checks.jsonl", "w") as f:
    for aid in sorted(cands):
        if aid in merge:
            continue
        ps = sorted(papers[aid] + [p for x, k in merge.items() if k == aid for p in papers[x]])
        last_year = ps[-1][0]
        latest = [p for p in ps if p[0] == last_year]
        insts = Counter(i for p in latest for i in p[2])
        inst = insts.most_common(1)[0][0] if insts else None
        raw = next((p[3] for p in latest if p[3]), None)
        parsed_ok = similar(inst, raw) if inst and raw else None
        if inst and raw and re.match(r"(university system of|state university system|.*\bsystem administration)", inst, re.I):
            parsed_ok = False   # OpenAlex picked the parent system, not the campus

        o = orcids.get(aid)
        orcid_status, orcid_cur, orcid_start = "no_orcid", None, None
        if o:
            rec = orc.get(o)
            if rec is None:
                orcid_status = "not_fetched"
            else:
                cur = [e for e in rec["employments"] if e["end"] is None and e["org"]]
                if not cur:
                    orcid_status = "orcid_empty"
                else:
                    cur.sort(key=lambda e: e["start"] or 0, reverse=True)
                    orcid_cur, orcid_start = cur[0]["org"], cur[0]["start"]
                    agree = any(similar(e["org"], inst) or similar(e["org"], raw) for e in cur)
                    if agree:
                        orcid_status = "agree"
                    elif (orcid_start or 0) > last_year:
                        orcid_status = "moved_after_paper"
                    else:
                        orcid_status = "disagree"
        # display rule: the most recent dated evidence wins.
        # Evidence: OpenAlex last known institution (from all of the author's works, any outlet), ORCID current
        # position, and the latest paper in our data. Ties go to OpenAlex, whose names are standardised.
        oa_name, oa_year = oa_current(aid)
        conflated = oa_year == "conflated"
        if conflated:
            oa_year = None
        ev = []
        if oa_name:
            ev.append((oa_year, 2, oa_name, "openalex"))
        if orcid_cur and orcid_status in ("moved_after_paper", "disagree", "agree"):
            ev.append(((orcid_start or 0), 1, orcid_cur, "orcid"))
        paper_inst = inst if parsed_ok is not False and inst and not BAD_INST.search(inst) else org_from_raw(raw)
        if paper_inst:
            ev.append((last_year, 0, paper_inst, "paper"))
        if conflated and orcid_cur:
            ev = [(orcid_start or 0, 1, orcid_cur, "orcid")]
        if ev:
            dyear, _, disp, src = max(ev)
            if src == "orcid" and oa_name and oa_year and oa_year >= (orcid_start or 0):
                dyear, disp, src = oa_year, oa_name, "openalex"
        else:
            disp, src, dyear = None, None, None
        stats[("display", src if disp else None)] += 1
        stats[("parsed_ok", parsed_ok)] += 1
        stats[("orcid", orcid_status)] += 1
        f.write(json.dumps({
            "author_id": aid, "name": names[aid], "orcid": o, "last_year": last_year,
            "inst": inst, "raw": raw, "parsed_ok": parsed_ok,
            "orcid_status": orcid_status, "orcid_current": orcid_cur, "orcid_start": orcid_start,
            "display_inst": disp, "display_source": src, "display_year": dyear, "oa_conflated": conflated,
        }, ensure_ascii=False) + "\n")

print(f"candidates {len(cands):,}; merges {len(merge)} (name-rule {auto_merged}); possible splits for review {len(rows)}")
for k, v in sorted(stats.items(), key=str):
    print(k, v)
