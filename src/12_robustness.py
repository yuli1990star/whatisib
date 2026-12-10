"""Keyword definition of IB as a robustness check on the neighbour vote (method page).
Writes data/robustness.json."""
import json, re
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
PAT = [r"\binternational", r"\bmultinational|\bMNEs?\b|\bMNCs?\b", r"\bforeign", r"\bFDI\b|direct investment",
       r"cross[- ](border|national|cultural|country)", r"\bglobal", r"\bcountr(y|ies)\b", r"\bsubsidiar", r"\bexpatriat",
       r"\bexport|\bimport(s|ing|ers?)\b", r"emerging (market|econom)", r"\boffshor", r"\b(host|home)[- ]countr",
       r"(institutional|cultural|psychic) distance", r"internationali[sz]"]
RX = [re.compile(p, re.I) for p in PAT]
S = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
ex = set(json.load(open(D / "exclude_ids.json")))
c = Counter()
for l in open(D / "corpus.jsonl"):
    w = json.loads(l)
    if w["work_id"] in ex or not w["abstract"] or w["group"] in ("ib_anchor", "ib_corpus"):
        continue
    k = sum(bool(r.search(w["title"] + ". " + w["abstract"])) for r in RX)
    vote = (S[w["work_id"]].get("ib_vote") or 0) >= 0.5
    kw = k >= 2
    c[(vote, kw)] += 1
    if vote:
        c["vote_any_kw"] += k >= 1
out = {"keywords": PAT, "both": c[(True, True)], "vote_only": c[(True, False)], "keyword_only": c[(False, True)],
       "neither": c[(False, False)]}
out["vote_with_any_keyword_pct"] = round(100 * c["vote_any_kw"] / (out["both"] + out["vote_only"]))
out["vote_with_keywords_pct"] = round(100 * out["both"] / (out["both"] + out["vote_only"]))
out["keyword_with_vote_pct"] = round(100 * out["both"] / (out["both"] + out["keyword_only"]))
json.dump(out, open(D / "robustness.json", "w"), indent=1)
print({k: v for k, v in out.items() if k != "keywords"})
