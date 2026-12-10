"""For the few scholars whose ORCID record writes their name in a different order from OpenAlex, read the order
the publisher deposited with Crossref for one of their papers (given name, family name)."""
import json, unicodedata, urllib.request, urllib.parse
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
n = lambda s: " ".join(unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("-", " ").replace(".", " ").split())
cands = json.load(open(D / "name_order_candidates.json"))
out = json.load(open(D / "crossref_names.json")) if (D / "crossref_names.json").exists() else {}
for aid, (doi, name) in cands.items():
    if aid in out: continue
    d = doi.replace("https://doi.org/", "")
    try:
        js = json.load(urllib.request.urlopen(f"https://api.crossref.org/works/{urllib.parse.quote(d)}", timeout=30))
    except Exception as e:
        print("failed", doi, e); continue
    for a in js["message"].get("author", []):
        full = f"{a.get('given', '')} {a.get('family', '')}".strip()
        if sorted(n(full).split()) == sorted(n(name).split()):
            out[aid] = full; print(name, "->", full); break
json.dump(out, open(D / "crossref_names.json", "w"), ensure_ascii=False, indent=0)
