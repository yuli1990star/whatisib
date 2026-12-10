"""Build the static site into build/site from data/ and site_src/.

Interim rule until IB scores exist: an IB paper is a paper in an IB journal.
A paper outside the IB journals also counts as IB when its nearest-neighbour vote
(share of IB-journal papers among its 20 most similar papers from other journals) >= IB_VOTE.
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
IB_VOTE = 0.5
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
EXCLUDE = set(json.load(open(D / "exclude_ids.json"))) if (D / "exclude_ids.json").exists() else set()
if (D / "scores.jsonl").exists():
    for l in open(D / "scores.jsonl"):
        r = json.loads(l); scores[r["work_id"]] = r

papers, by_author = {}, defaultdict(list)
merge = json.load(open(D / "author_merge.json"))
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in EXCLUDE:
        continue
    sc = scores.get(w["work_id"])
    is_ib = w["group"] in IB_GROUPS or bool(sc and sc.get("ib_vote") is not None and sc["ib_vote"] >= IB_VOTE)
    if not is_ib:
        continue          # the site lists IB papers only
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
    n_ib = len(ps)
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
        topics_out.append({"label": (labels.get("topics") or {}).get(str(t), f"Topic {t + 1}"), "cx": cx, "cy": cy,
                           "colour": reg_colour[t_reg[t]], "region": t_reg[t]})
    regions_out = []
    for k in range(n_r):
        cx, cy = centre(rarr == k)
        regions_out.append({"label": (labels.get("regions") or {}).get(str(k), f"Region {k + 1}"), "cx": cx, "cy": cy,
                            "n": int((rarr == k).sum())})
    W = [papers[r["work_id"]] for r in L]
    CH = 2000
    map_files = {
        "points": {"n": n_map, "x": qx.tolist(), "y": qy.tolist(), "t": tarr.tolist(),
                   "yr": [w["year"] for w in W], "j": [jidx[w["journal"]] for w in W], "p": pull.tolist(),
                   "y0": min(w["year"] for w in W), "y1": max(w["year"] for w in W), "chunk": CH,
                   "journals": [{"abbr": j, "name": journals[j]["name"], "group": journals[j]["group"]} for j in jlist],
                   "topics": topics_out, "regions": sorted(regions_out, key=lambda r: -r["n"])},
        "meta": [[[w["title"], w["authors"], w["doi"]] for w in W[s:s + CH]] for s in range(0, n_map, CH)],
    }
site = {
    "n_papers_fmt": f"{len(papers):,}", "n_mapped_fmt": f"{n_map:,}", "n_journals": len(cov), "n_map_journals": len(cov),
    "start_year": S["start_year"], "end_year": S["end_year"],
    "n_scholars_fmt": f"{len(scholars):,}", "active_since": ACTIVE_SINCE,
    "data_date": "10 December 2026", "zenodo_doi": None,
    "repo_url": "https://github.com/yuli1990star/whatisib", "map_ready": map_files is not None,
}

# ---- render
if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC / "static", OUT / "static")
(OUT / "CNAME").write_text("whatisib.org\n")      # GitHub Pages custom domain
(OUT / ".nojekyll").write_text("")
env = Environment(loader=FileSystemLoader(SRC / "templates"), autoescape=select_autoescape())
def render(tpl, path, **kw):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(env.get_template(tpl).render(s=site, **kw))

if map_files:
    (OUT / "static" / "map" / "meta").mkdir(parents=True)
    (OUT / "static" / "map" / "points.json").write_text(json.dumps(map_files["points"], separators=(",", ":")))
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
            tl.append({"label": lab, "slug": slug(lab), "n": d["n"], "spark": svg(series(d), 132, 30), "t": t})
        regions_pg.append({"label": reg["label"], "topics": tl})
    regions_pg.sort(key=lambda r: -sum(t["n"] for t in r["topics"]))
    authors_all = authors
    for r in regions_pg:
        for t in r["topics"]:
            d = TD["topics"][str(t["t"])]
            page = {"label": t["label"], "region": r["label"], "n": d["n"], "desc": None,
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
    render("themes.html", "themes/index.html", page="themes", regions=regions_pg, n_topics=len(TD["topics"]),
           w0=wins[first], w1=wins[last] + 4)
# ---- drift chart for the home page
drift = None
if (D / "drift.json").exists():
    import sys as _sys; _sys.path.insert(0, str(ROOT / "src"))
    from chart_svg import drift_chart, drift_table
    DR = json.load(open(D / "drift.json"))
    ser = {k: DR["similarity"][k] for k in ["SMJ", "AER", "JM", "JF", "JAP"]}
    drift = {"chart": drift_chart(DR["windows"], ser), "table": drift_table(DR["windows"], ser)}
render("home.html", "index.html", page="home", drift=drift)
render("scholars.html", "scholars/index.html", page="scholars")
for sc in scholars:
    render("scholar.html", f"scholars/{sc['id']}/index.html", page="scholars", a=sc)
rob = json.load(open(D / "robustness.json")) if (D / "robustness.json").exists() else {}
rob["n_keywords"] = len(rob.get("keywords", []))
rob["n_vote"] = f"{sum(1 for p in papers.values() if journals[p['journal']]['group'] not in IB_GROUPS):,}"
jibs_table = ""
if (D / "drift.json").exists():
    jibs_table = drift_table(DR["windows"], {k: DR["similarity_jibs_only"][k] for k in ["SMJ", "AER", "JM", "JF", "JAP"]})
render("method.html", "method/index.html", page="method", journals=jt, decades=decades, coverage=coverage,
       rob=rob, jibs_table=jibs_table, n_other_journals=len(journals) - 7)
(OUT / "static" / "scholars.json").write_text(json.dumps(
    [[s["id"], s["name"], s["inst"] or "", s["n_ib"], s["first_year"], s["last_year"]] for s in scholars],
    ensure_ascii=False, separators=(",", ":")))
print(f"built {len(scholars):,} scholar pages; papers {len(papers):,}; mapped {n_map:,}")
