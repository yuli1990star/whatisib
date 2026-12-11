"""OpenAlex prints some scholars' names in the script of their own language (Cyrillic, Greek, Chinese, Japanese).
The journals in our data print them in Latin letters. For each such scholar, read the name the publisher deposited
with Crossref for one of their papers, at the same author position. Writes data/latin_names.json."""
import json, unicodedata, urllib.request, urllib.parse
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
nonlatin = lambda s: sum(1 for ch in s or "" if ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN"))
ex = set(json.load(open(D / "exclude_ids.json")))
out = json.load(open(D / "latin_names.json")) if (D / "latin_names.json").exists() else {}
todo, nodoi = {}, set()
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in ex: continue
    if not w["doi"]:
        nodoi |= {a["author_id"] for a in w["authors"] if a.get("author_id") and nonlatin(a["name"]) > 1 and a["author_id"] not in out}
        continue
    for k, a in enumerate(w["authors"]):
        aid = a.get("author_id")
        if aid and nonlatin(a["name"]) > 1 and aid not in out:
            todo.setdefault(aid, []).append((w["doi"], k, len(w["authors"]), a["name"]))
for aid, cands in todo.items():
    for doi, k, n, name in cands[:3]:
        d = doi.replace("https://doi.org/", "")
        try:
            js = json.load(urllib.request.urlopen(f"https://api.crossref.org/works/{urllib.parse.quote(d)}", timeout=30))
        except Exception as e:
            print("failed", doi, e); continue
        au = js["message"].get("author", [])
        if len(au) != n: continue
        full = f"{au[k].get('given', '')} {au[k].get('family', '')}".strip()
        if full.isupper(): full = full.title()
        if full and not nonlatin(full):
            out[aid] = full; print(name, "->", full); break
# papers without a DOI: use a Latin spelling that OpenAlex lists among the person's other names
for aid in [a for a in todo if a not in out] + [a for a in nodoi if a not in out]:
    try:
        js = json.load(urllib.request.urlopen(f"https://api.openalex.org/authors/{aid}", timeout=30))
    except Exception as e:
        print("failed", aid, e); continue
    alts = [n for n in js.get("display_name_alternatives") or [] if n and not nonlatin(n) and len(n.split()) >= 2]
    if alts:
        best = max(alts, key=lambda n: (not n.isupper(), len(n)))
        best = best.title() if best.isupper() else best
        if "," in best: f, g = [x.strip() for x in best.split(",", 1)]; best = f"{g} {f}"
        out[aid] = best; print(js.get("display_name"), "->", out[aid])
json.dump(out, open(D / "latin_names.json", "w"), ensure_ascii=False, indent=0)
print(len(out), "names;", len([a for a in todo if a not in out]), "not found")
