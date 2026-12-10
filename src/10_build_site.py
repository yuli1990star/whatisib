"""Build the static site into build/site from data/ and site_src/.

Interim rule until IB scores exist: an IB paper is a paper in an IB journal.
When data/scores.jsonl exists, a paper also counts as IB if ib_score >= IB_THRESHOLD.
Nothing from data/ that is not meant to be public (abstracts, embeddings) is written out.
"""
import json, shutil, datetime
from collections import defaultdict, Counter
from pathlib import Path
import yaml, pycountry
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
D, SRC, OUT = ROOT / "data", ROOT / "site_src", ROOT / "build" / "site"
IB_GROUPS = {"ib_anchor", "ib_corpus"}
IB_THRESHOLD = None          # set after calibration (task 4)
MIN_IB_PAPERS = 2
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

# ---- papers
scores = {}
if (D / "scores.jsonl").exists() and IB_THRESHOLD is not None:
    for l in open(D / "scores.jsonl"):
        r = json.loads(l); scores[r["work_id"]] = r

papers, by_author = {}, defaultdict(list)
merge = json.load(open(D / "author_merge.json"))
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    sc = scores.get(w["work_id"])
    is_ib = w["group"] in IB_GROUPS or bool(sc and sc["ib_score"] >= IB_THRESHOLD)
    names = [a["name"] for a in w["authors"]]
    papers[w["work_id"]] = {
        "title": w["title"], "doi": w["doi"], "year": w["year"], "journal": w["journal"],
        "authors": ", ".join(names[:6]) + (" et al." if len(names) > 6 else ""),
        "ib": is_ib, "has_abs": bool(w["abstract"]),
    }
    seen = set()
    for a in w["authors"]:
        aid = merge.get(a.get("author_id"), a.get("author_id"))
        if aid and aid not in seen:
            seen.add(aid); by_author[aid].append(w["work_id"])

# ---- scholars
checks = {json.loads(l)["author_id"]: json.loads(l) for l in open(D / "author_checks.jsonl")}
authors = {json.loads(l)["author_id"]: json.loads(l) for l in open(D / "authors.jsonl")}
scholars = []
for aid, wids in by_author.items():
    ps = sorted((papers[w] for w in wids), key=lambda p: (-p["year"], p["title"] or ""))
    n_ib = sum(p["ib"] for p in ps)
    if n_ib < MIN_IB_PAPERS:
        continue
    a, c = authors[aid], checks.get(aid, {})
    src = c.get("display_source")
    scholars.append({
        "id": aid, "name": a["name"], "orcid": a["orcid"],
        "inst": c.get("display_inst"),
        "country": country_name((a.get("latest_inst") or {}).get("country")) if src == "paper" else None,
        "inst_year": c.get("display_year"), "inst_src": src,
        "n_ib": n_ib, "n_papers": len(ps),
        "first_year": min(p["year"] for p in ps), "last_year": max(p["year"] for p in ps),
        "papers": [dict(p, journal=journals[p["journal"]]["name"]) for p in ps],
    })
scholars.sort(key=lambda s: (-s["n_ib"], s["name"]))

# ---- coverage table
decades = list(range(1970, 2030, 10))
cov = defaultdict(lambda: [[0, 0] for _ in decades])
for p in papers.values():
    cell = cov[p["journal"]][(p["year"] - 1970) // 10]
    cell[0] += 1; cell[1] += p["has_abs"]
order = list(journals)
coverage = [{"j": j, "cells": [round(100 * b / a) if a >= 10 else None for a, b in cov[j]]} for j in order if j in cov]
jt = []
for j in order:
    if j in cov:
        n = sum(a for a, _ in cov[j]); k = sum(b for _, b in cov[j])
        jt.append({"name": journals[j]["name"], "role": journals[j]["role"], "n": f"{n:,}", "pct": round(100 * k / n)})

# ---- map export (only when the layout exists)
REGION_PALETTE = ["#2F6DB5", "#D9822B", "#169C83", "#C9A100", "#C85A8E", "#4F8A2E", "#6B5BC4", "#C2453D"]
layout_f = D / "map_layout.jsonl"
map_files = None
n_map = 0
if layout_f.exists():
    import numpy as np
    L = [json.loads(l) for l in open(layout_f)]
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
    jlist = [j for j in journals if journals[j]["group"] != "reference_anchors"]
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
        topics_out.append({"label": (labels.get("topics") or {}).get(str(t), f"Topic {t + 1}"), "cx": cx, "cy": cy,
                           "colour": reg_colour[t_reg[t]], "region": t_reg[t]})
    regions_out = []
    for k in range(n_r):
        cx, cy = centre(rarr == k)
        regions_out.append({"label": (labels.get("regions") or {}).get(str(k), f"Region {k + 1}"), "cx": cx, "cy": cy})
    W = [papers[r["work_id"]] for r in L]
    CH = 2000
    map_files = {
        "points": {"n": n_map, "x": qx.tolist(), "y": qy.tolist(), "t": tarr.tolist(),
                   "yr": [w["year"] for w in W], "j": [jidx[w["journal"]] for w in W], "p": pull.tolist(),
                   "y0": min(w["year"] for w in W), "y1": max(w["year"] for w in W), "chunk": CH,
                   "journals": [{"abbr": j, "name": journals[j]["name"], "group": journals[j]["group"]} for j in jlist],
                   "topics": topics_out, "regions": regions_out},
        "meta": [[[w["title"], w["authors"], w["doi"]] for w in W[s:s + CH]] for s in range(0, n_map, CH)],
    }
site = {
    "n_papers_fmt": f"{len(papers):,}", "n_mapped_fmt": f"{n_map:,}", "n_journals": len(cov), "n_map_journals": sum(1 for j in journals if journals[j]["group"] != "reference_anchors" and j in cov),
    "start_year": S["start_year"], "end_year": S["end_year"],
    "n_scholars_fmt": f"{len(scholars):,}", "active_since": ACTIVE_SINCE,
    "data_date": "10 December 2026", "zenodo_doi": None,
    "repo_url": "https://github.com/yuli1990star/whatisib", "map_ready": map_files is not None,
}

# ---- render
if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC / "static", OUT / "static")
env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape())
def render(tpl, path, **kw):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(env.get_template(tpl).render(s=site, **kw))

if map_files:
    (OUT / "static" / "map" / "meta").mkdir(parents=True)
    (OUT / "static" / "map" / "points.json").write_text(json.dumps(map_files["points"], separators=(",", ":")))
    for k, chunk in enumerate(map_files["meta"]):
        (OUT / "static" / "map" / "meta" / f"{k}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")))
render("home.html", "index.html", page="home")
render("scholars.html", "scholars/index.html", page="scholars")
for sc in scholars:
    render("scholar.html", f"scholars/{sc['id']}/index.html", page="scholars", a=sc)
render("method.html", "method/index.html", page="method", journals=jt, decades=decades, coverage=coverage,
       method_intro=(f"The map places {n_map:,} research papers by the text of their title and abstract. "
                     f"Papers without a usable abstract stay in the scholar directory and in the counts, "
                     f"but not on the map. Papers from the four discipline journals are used as reference "
                     f"points and are not drawn."))
(OUT / "static" / "scholars.json").write_text(json.dumps(
    [[s["id"], s["name"], s["inst"] or "", s["n_ib"], s["first_year"], s["last_year"]] for s in scholars],
    ensure_ascii=False, separators=(",", ":")))
print(f"built {len(scholars):,} scholar pages; papers {len(papers):,}; mapped {n_map:,}")
