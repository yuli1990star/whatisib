"""World events and IB research: for each event, IB papers whose title or abstract mentions it.
Draft list for review; patterns are case-insensitive regular expressions."""
import json, re, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; D = ROOT / "data"
sys.path.insert(0, str(ROOT / "src")); from ibdef import is_ib
EVENTS = [
 (1971, "Collapse of Bretton Woods", r"bretton woods|nixon shock|floating exchange rate"),
 (1973, "First oil crisis", r"oil (crisis|shock|embargo)|\bOPEC\b"),
 (1978, "China's reform and opening", r"open(ing)?[- ]door policy|reform and opening|china'?s (economic |market )?(reform|transition|opening)|chinese (economic |market )?reform"),
 (1982, "Latin American debt crisis", r"latin american debt|third[- ]world debt|\bLDC debt|1980s debt crisis|international debt crisis"),
 (1985, "Plaza Accord", r"plaza accord"),
 (1986, "Uruguay Round of GATT", r"uruguay round|\bGATT\b"),
 (1989, "Fall of the Berlin Wall", r"berlin wall|fall of communism|post-?communis|collapse of communism"),
 (1991, "Dissolution of the Soviet Union", r"former soviet|post-?soviet|collapse of the soviet|dissolution of the soviet|break-?up of the soviet|\bCIS\b countries"),
 (1991, "India's economic liberalization", r"india.{0,40}liberali[sz]|liberali[sz].{0,40}india"),
 (1992, "EU single market and Maastricht", r"single (european )?market|maastricht|europe 1992|EC 1992"),
 (1994, "North American Free Trade Agreement (NAFTA)", r"\bNAFTA\b|north american free trade"),
 (1995, "Founding of the WTO", r"world trade organi[sz]ation|\bWTO\b"),
 (1997, "Asian financial crisis", r"asian (financial |economic )?crisis|east asian crisis|1997 crisis"),
 (1998, "Russian financial crisis", r"russian (financial )?crisis|1998 crisis"),
 (1999, "Introduction of the euro", r"\beuro\b(?! ?[0-9])|eurozone|euro area|monetary union|\bEMU\b"),
 (2001, "China joins the WTO", r"china'?s (wto )?accession|accession to the wto|china.{0,80}(\bWTO\b|world trade organi[sz]ation)"),
 (2001, "September 11 attacks and terrorism", r"terroris|9/11|september 11"),
 (2004, "EU eastern enlargement", r"(eu|eastern|european union) enlargement|accession countries|new member states"),
 (2008, "Global financial crisis", r"global financial crisis|great recession|financial crisis of 2008|2008 (financial )?crisis|2007.{0,5}2008 crisis|\bGFC\b|great trade collapse|collapse of (global |world |international )?trade|2009 (trade )?collapse"),
 (2010, "European sovereign debt crisis", r"sovereign debt crisis|euro(zone)? crisis|greek (debt )?crisis"),
 (2010, "Arab Spring", r"arab spring"),
 (2011, "Fukushima and the Japan earthquake", r"fukushima|great east japan|t[oō]hoku earthquake"),
 (2013, "Belt and Road Initiative", r"belt and road|one belt|\bBRI\b"),
 (2013, "Rana Plaza collapse", r"rana plaza|bangladesh accord|accord on fire and building safety|bangladesh.{0,60}(garment|apparel|factory|factories|collapse)|(garment|apparel).{0,60}bangladesh"),
 (2016, "THAAD dispute between South Korea and China", r"\bTHAAD\b|terminal high altitude|missile defen[cs]e.{0,80}(korea|china)|(korea|korean).{0,80}(boycott|retaliat|sanction).{0,40}china|\blotte\b"),
 (1997, "Sanctions on Burma (Myanmar)", r"myanmar|burma"),
 (2021, "Myanmar military coup", r"myanmar|burma"),
 (2014, "Annexation of Crimea and sanctions", r"crimea|2014 russia.?ukraine|sanctions? (on|against) russia|russia.{0,30}sanction"),
 (2015, "Paris climate agreement", r"paris (climate )?(agreement|accord)|\bCOP ?(2[1-9]|3[0-9])\b|glasgow climate|conference of the parties|\bUNFCCC\b|nationally determined contribution|net[- ]zero (target|pledge|commitment|transition)"),
 (2016, "Brexit", r"brexit"),
 (2016, "Rise of populism and deglobalization", r"populis|deglobali[sz]|anti-?globali[sz]|economic nationalism|slowbali[sz]"),
 (2018, "US-China trade war", r"trade war|trade tension|u\.?s\.?[- ]china (trade|tension|conflict|rivalry)"),
 (2020, "COVID-19 pandemic", r"covid|pandemic|coronavirus|sars-cov"),
 (2015, "OECD tax reform (BEPS and global minimum tax)", r"global minimum tax|pillar two|\bBEPS\b|base erosion"),
 (2022, "Russia-Ukraine War", r"invasion of ukraine|war in ukraine|russia.?ukraine (war|conflict)|russo-ukrainian|ukraine war|(russia|russian).{0,15}(invasion|war\b)"),
 (1939, "Second World War", r"world war (ii|two|2)\b|second world war|post-?war (japan|germany|europe)"),
 (1977, "US FCPA and the OECD anti-bribery convention", r"foreign corrupt practices act|\bFCPA\b|anti-?bribery convention|convention on combating bribery"),
 (2000, "US grants China permanent normal trade relations", r"permanent normal trade relations|\bPNTR\b"),
 (2002, "Sarbanes-Oxley and the Enron-era scandals", r"sarbanes|\bSOX\b|\benron\b|worldcom"),
 (2005, "Mandatory IFRS adoption", r"\bIFRS\b|international financial reporting standards"),
 (2008, "Sichuan (Wenchuan) earthquake", r"sichuan earthquake|wenchuan"),
 (2012, "China-Japan island dispute and boycotts", r"senkaku|diaoyu|anti-japanese (social )?(protest|demonstration|sentiment|boycott|movement)s?|island dispute"),
 (2016, "Trump election and America First", r"\btrump\b|america first"),
 (2019, "US-China tech decoupling and export controls", r"huawei|entity list|chips (and science )?act|tech(nology|no)?[- ]?(cold war|decoupling)|semiconductor (export|sanction|war)|export controls? (on|against|targeting) (china|chinese)"),
 (2022, "Generative AI (ChatGPT)", r"chatgpt|generative (ai|artificial intelligence)|large language models?|\bLLMs?\b|\bGPT-?[34]"),
]
S = {json.loads(l)["work_id"]: json.loads(l) for l in open(D / "scores.jsonl")}
ex = set(json.load(open(D / "exclude_ids.json")))
IB = [w for w in (json.loads(l) for l in open(D / "corpus.jsonl")) if w["work_id"] not in ex and is_ib(w, S.get(w["work_id"]))]

CAT = {"Economic and financial crises": ["Collapse of Bretton Woods", "First oil crisis", "Latin American debt crisis", "Asian financial crisis",
                                          "Russian financial crisis", "Global financial crisis", "European sovereign debt crisis"],
       "Trade and economic integration": ["Plaza Accord", "Uruguay Round of GATT", "EU single market and Maastricht", "North American Free Trade Agreement (NAFTA)", "Founding of the WTO",
                                          "Introduction of the euro", "US grants China permanent normal trade relations", "China joins the WTO", "EU eastern enlargement"],
       "Reforms, rules and state policy": ["US FCPA and the OECD anti-bribery convention", "China's reform and opening", "India's economic liberalization",
                                           "Sarbanes-Oxley and the Enron-era scandals", "Mandatory IFRS adoption", "Belt and Road Initiative",
                                           "Paris climate agreement", "OECD tax reform (BEPS and global minimum tax)"],
       "Politics and conflict": ["Second World War", "Fall of the Berlin Wall", "Dissolution of the Soviet Union", "September 11 attacks and terrorism",
                                 "Arab Spring", "China-Japan island dispute and boycotts", "THAAD dispute between South Korea and China", "Myanmar military coup", "Sanctions on Burma (Myanmar)", "Annexation of Crimea and sanctions", "Brexit",
                                 "Rise of populism and deglobalization", "Trump election and America First", "US-China trade war",
                                 "US-China tech decoupling and export controls", "Russia-Ukraine War"],
       "Disasters and pandemics": ["Sichuan (Wenchuan) earthquake", "Fukushima and the Japan earthquake", "Rana Plaza collapse", "COVID-19 pandemic"],
       "Technology": ["Generative AI (ChatGPT)"]}
CAT_OF = {e: c for c, es in CAT.items() for e in es}
REV = json.load(open(D / "event_review.json"))
STUDIED = {(e, w) for e, w, _ in REV["studied"]}; MENTIONED = {(e, w) for e, w, _ in REV["mentioned"]}
out = []
EVENTS.sort(key=lambda e: e[0])
for year, name, pat in EVENTS:
    rx = re.compile(pat, re.I)
    # papers matched by their title or abstract, plus papers added by hand in the review file (an abstract may not name the event)
    found = [w for w in IB if rx.search((w["title"] or "") + ". " + (w["abstract"] or "")) or (name, w["work_id"]) in STUDIED]
    unreviewed = [w["title"] for w in found if (name, w["work_id"]) not in STUDIED | MENTIONED]
    if unreviewed: print("  not yet reviewed:", name, unreviewed[:5])
    hits = [w for w in found if (name, w["work_id"]) in STUDIED and w["year"] >= year]
    after = sorted(w["year"] for w in hits if w["year"] >= year)
    by = Counter(w["year"] for w in hits)
    out.append({"year": year, "event": name, "pattern": pat, "n": len(hits), "n_mentioned_only": len(found) - len([w for w in found if (name, w["work_id"]) in STUDIED]), "n_before": sum(1 for w in hits if w["year"] < year),
                "first_after": after[0] if after else None, "lag": (after[0] - year) if after else None,
                "peak": max(by, key=by.get) if by else None, "by_year": dict(sorted(by.items())),
                "ids_by_year": {y: [w["work_id"] for w in sorted(hits, key=lambda w: -w["cited_by_count"]) if w["year"] == y] for y in sorted(by)},
                "category": CAT_OF.get(name), "top": [w["work_id"] for w in sorted(hits, key=lambda w: -w["cited_by_count"])[:3]], "examples": [w["title"] for w in sorted(hits, key=lambda w: -w["cited_by_count"])[:3]]})
json.dump(out, open(D / "events.json", "w"), indent=1, ensure_ascii=False)
for e in out:
    print(f"{e['year']} {e['event'][:38]:38s} n={e['n']:4d} before={e['n_before']:3d} first={e['first_after']} peak={e['peak']}  | {e['examples'][0][:70] if e['examples'] else ''}")
