"""The one definition of an IB paper, used by every later step.

A paper is an IB paper if it appeared in one of the seven IB journals, or if
  (a) at least half of its 20 most similar papers in other journals are IB-journal papers (neighbour vote), and
  (b) its title or abstract uses at least one IB term from IB_TERMS.
Rule (b) removes papers whose neighbours are IB papers only because they share a generic subject
(for example buyer-seller trust in marketing) without any international content.

Papers near the boundary were read one by one (data/ai_review.json; criteria in data/review/criteria.md):
those with a vote of 0.40 to 0.49 and an IB term, those with a vote of at least 0.5 but no IB term, and those
without an abstract whose title has an IB term. For these papers the reading decides, not the rule.
Hand decisions (data/manual_ib.json) override everything.
"""
import re, json
from pathlib import Path
# papers added or removed by hand after reading them (each with the reason), see data/manual_ib.json
_MF = Path(__file__).resolve().parents[1] / "data" / "manual_ib.json"
_MAN = json.load(open(_MF)) if _MF.exists() else {"include": [], "exclude": []}
MANUAL_IN = {r[0] for r in _MAN.get("include", [])}
MANUAL_OUT = {r[0] for r in _MAN.get("exclude", [])}
_AF = Path(__file__).resolve().parents[1] / "data" / "ai_review.json"
AI_REVIEW = {k: v["ib"] for k, v in (json.load(open(_AF)) if _AF.exists() else {}).items()}

IB_GROUPS = {"ib_anchor", "ib_corpus"}
VOTE_MIN = 0.5
IB_TERMS = [r"\binternational", r"\bmultinational|\bMNEs?\b|\bMNCs?\b", r"\bforeign", r"\bFDI\b|direct investment",
            r"cross[- ](border|national|cultural|country)", r"\bglobal", r"\bcountr(y|ies)\b", r"\bsubsidiar", r"\bexpatriat",
            r"\bexport|\bimport(s|ing|ers?)\b", r"emerging (market|econom)", r"\boffshor", r"\b(host|home)[- ]countr",
            r"(institutional|cultural|psychic) distance", r"internationali[sz]",
            # added 2026-12-11 after reviewing missed papers (e.g. Caldara and Iacoviello 2022 on geopolitical risk)
            r"geopolit", r"\bsanction", r"\btariff", r"trade (war|polic|barrier|agreement|liberali)", r"protectionis",
            r"de-?globali", r"\b(re|near)shor", r"\bdecoupl", r"export control"]
_RX = [re.compile(p, re.I) for p in IB_TERMS]

def has_ib_term(title, abstract):
    text = (title or "") + ". " + (abstract or "")
    return any(r.search(text) for r in _RX)

def is_ib(work, score):
    """work: corpus record (needs group, title, abstract); score: scores.jsonl record or None."""
    if work["group"] in IB_GROUPS:
        return True
    if work.get("work_id") in MANUAL_IN:
        return True
    if work.get("work_id") in MANUAL_OUT:
        return False
    if work.get("work_id") in AI_REVIEW:
        return AI_REVIEW[work["work_id"]]
    v = score.get("ib_vote") if score else None
    return v is not None and v >= VOTE_MIN and has_ib_term(work["title"], work.get("abstract"))
