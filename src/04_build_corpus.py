#!/usr/bin/env python3
"""
Step 2: build the clean research-article corpus.

A record is a research article if it is not OpenAlex paratext, its title is
not a known non-research form (index, editorial, reviewer thanks, erratum,
comment, reply, book review...), and either it has an abstract or it runs
at least 5 pages. Short items without an abstract are book reviews,
comments and notes, and are dropped.

Output: data/corpus.jsonl (one research article per line, with abstract
and abstract_source; abstract may be null for long articles we could not
patch) and data/corpus_report.json.
"""
import json, os, re, glob, collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=json.load(open(f"{ROOT}/config/sources_resolved.json"))
ab={}
for l in open(f"{ROOT}/data/abstracts.jsonl"):
    d=json.loads(l); ab[d["work_id"]]=d
pg={}
for l in open(f"{ROOT}/data/pages.jsonl"):
    d=json.loads(l); pg[d["work_id"]]=d
NONRES=re.compile(r"^\s*(book reviews?|reviews? of|review:|comments?\b|reply|a reply|rejoinder|response to|erratum|errata|corrigendum|correction|retraction|editorial|editor'?s? (note|introduction|comments)|from the editors?|in memoriam|obituary|introduction to (the )?special|call for papers|thanks to|acknowledg|reviewers|ad hoc reviewers|index|keyword index|key word index|volume \d+ index|announcement|letters? to|news|minutes|report of the|program of|abstracts of|book notes?|books received|note from)",re.I)
def pages(w):
    p=pg.get(w)
    if not p: return None
    try: return int(p["last_page"])-int(p["first_page"])+1
    except: return None
out=open(f"{ROOT}/data/corpus.jsonl","w")
rep=collections.defaultdict(lambda:collections.Counter())
for f in sorted(glob.glob(f"{ROOT}/data/works_raw/*.jsonl")):
    j=os.path.basename(f)[:-6]
    for l in open(f):
        w=json.loads(l)
        if not w["year"] or w["year"]<1970: continue
        a=ab[w["work_id"]]; n=pages(w["work_id"])
        para=(pg.get(w["work_id"]) or {}).get("is_paratext")
        if para or NONRES.match(w["title"] or ""):
            rep[j]["dropped_nonresearch"]+=1; continue
        if not a["abstract"] and (n is None or n<5):
            rep[j]["dropped_short_no_abstract"]+=1; continue
        if not w["title"]:
            rep[j]["dropped_no_title"]+=1; continue
        rec={k:w[k] for k in ["work_id","doi","journal","title","year","authors","n_authors","cited_by_count","counts_by_year","referenced_works"]}
        rec["group"]=src[j]["group"]; rec["pages"]=n
        rec["abstract"]=a["abstract"]; rec["abstract_source"]=a["abstract_source"]
        out.write(json.dumps(rec,ensure_ascii=False)+"\n")
        rep[j]["kept"]+=1; rep[j]["kept_with_abstract"]+=bool(a["abstract"])
json.dump(rep,open(f"{ROOT}/data/corpus_report.json","w"),indent=1)
T=collections.Counter()
for j,c in rep.items(): T.update(c)
print(dict(T))
