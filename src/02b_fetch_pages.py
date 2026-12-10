#!/usr/bin/env python3
"""Step 1c: light re-fetch of page ranges and paratext flags, used to tell
research articles from book reviews, comments and other short items."""
import json, os, time, requests
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K=os.environ["OPENALEX_API_KEY"]
src=json.load(open(f"{ROOT}/config/sources_resolved.json"))
out=open(f"{ROOT}/data/pages.jsonl","w")
for ab,s in src.items():
    cur="*"; n=0
    while cur:
        r=requests.get("https://api.openalex.org/works",params={"filter":f"primary_location.source.id:{s['openalex_id']},type:article,publication_year:1970-2026","select":"id,biblio,is_paratext","per_page":200,"cursor":cur,"api_key":K},timeout=90).json()
        for w in r.get("results",[]):
            b=w.get("biblio") or {}
            out.write(json.dumps({"work_id":w["id"].rsplit("/",1)[-1],"first_page":b.get("first_page"),"last_page":b.get("last_page"),"is_paratext":w.get("is_paratext")})+"\n"); n+=1
        cur=r.get("meta",{}).get("next_cursor") if r.get("results") else None
        time.sleep(0.1)
    print(ab,n,flush=True)
