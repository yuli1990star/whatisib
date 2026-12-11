"""Second-pass filter for non-research items that slipped through 04_build_corpus.
Writes data/exclude_ids.json; steps 08 onward skip these ids.
  1. recurring section titles (same title 3+ times in one journal, e.g. "Publications Received",
     "Dissertation Abstracts", "Discussion", "Management Insights")
  2. comments on other papers ("...: Comment", "... Comment")
  3. listing and housekeeping items matched by title
  4. exact duplicates (same journal, title and year): keep the first
  5. items OpenAlex files under one of our journals but that come from another journal of a similar name:
     titles mostly in a non-Latin script (Russian, Japanese, ...), and items in Management Science (since 1990)
     or the Journal of Marketing (since 2000) without a DOI; every genuine paper there has one
"""
import json, re, unicodedata
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
HOUSE = re.compile(r"^\s*(about (the )?authors?|notes? (about|on) (the )?(authors?|contributors)|publications received|"
                   r"contributors|in this issue|issue information|masthead|front matter|back matter|table of contents|"
                   r"list of referees|referees|board of editors|editorial board|information for authors|"
                   r"instructions (to|for) authors|foreword|preface|books? (received|reviewed)|recent publications|"
                   r"author index|subject index|cumulative index|volume information|dialogue|discussion|"
                   r"management insights|miscellanea|communications?\s*([\u2014:\-]|$)|dissertation abstracts|marketing abstracts|"
                   r"legal developments|marketing literature review|biblio service|independent auditors?.? report|"
                   r"report of (the )?independent auditor|committee on|american economic (association|review|journal)|"
                   r"american finance association|academy of management code)", re.I)
COMMENT = re.compile(r"(:|\.|\s)\s*comments?\s*$|^\s*comments? on\b", re.I)
norm = lambda t: re.sub(r"\W+", " ", (t or "").lower()).strip()
W = [json.loads(l) for l in open(D / "corpus.jsonl")]
rep = Counter((w["journal"], norm(w["title"])) for w in W)
seen, out, why = set(), [], Counter()
nonlatin = lambda t: sum(1 for ch in t or "" if ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN"))
NODOI = {"MS": 1990, "JM": 2000}
for w in W:
    if nonlatin(w["title"]) > 3 or (w["journal"] in NODOI and not w["doi"] and w["year"] >= NODOI[w["journal"]]):
        out.append(w["work_id"]); why["other journal"] += 1; continue
    k = (w["journal"], norm(w["title"]))
    if HOUSE.match(w["title"] or ""): out.append(w["work_id"]); why["housekeeping"] += 1
    elif COMMENT.search(w["title"] or ""): out.append(w["work_id"]); why["comment"] += 1
    elif rep[k] >= 3 and (k + (w["year"],)) not in seen and len(k[1].split()) <= 4:
        out.append(w["work_id"]); why["recurring title"] += 1
    elif (k + (w["year"],)) in seen: out.append(w["work_id"]); why["duplicate"] += 1
    seen.add(k + (w["year"],))
json.dump(out, open(D / "exclude_ids.json", "w"))
print(len(out), dict(why))
