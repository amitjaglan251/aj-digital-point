#!/usr/bin/env python3
"""Build a review-only vacancy feed from detected links. No auto-publishing."""
import json, re, os, hashlib
from datetime import datetime, timezone
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTO=os.path.join(ROOT,"auto-updates.json")
APPROVED=os.path.join(ROOT,"data","approved-vacancies.json")
OUT=os.path.join(ROOT,"data","approved-vacancies.json")
JOB=re.compile(r"(recruit|vacan|career|job|employment|apprent|hiring|advertisement|notification|staff.?selection|apply.?online|selection.?post|engagement)",re.I)
SKIP=re.compile(r"(admission|counselling|counseling|result|answer.?key|date.?sheet|exam.?schedule|scholarship)",re.I)
def main():
    if not os.path.exists(AUTO):
        print("auto-updates.json not found; nothing to propose"); return
    payload=json.load(open(AUTO,encoding="utf-8"))
    try: current=json.load(open(APPROVED,encoding="utf-8"))
    except (FileNotFoundError,json.JSONDecodeError): current={"schema_version":1,"vacancies":[]}
    existing={x.get("url") for x in current.get("vacancies",[])}
    leads=payload.get("all_updates",payload.get("updates",[]))
    added=[]
    for x in leads:
        title=str(x.get("title","")).strip()
        url=str(x.get("url","")).strip()
        category=str(x.get("category","")).strip()
        source=str(x.get("source","")).strip()
        if not title or not url.startswith("https://") or url in existing: continue
        hay=" ".join([title,category,source])
        if not JOB.search(hay) or SKIP.search(hay): continue
        private=bool(re.search(r"(private|company|career|ncs|apprenticeship|indeed|naukri|foundit)",hay,re.I))
        ident=hashlib.sha256(url.encode()).hexdigest()[:16]
        added.append({"id":ident,"title":title,"category":"Private Jobs" if private else category or "Government / Recruitment Notice","state":"Haryana" if re.search(r"haryana|hssc|hpsc",hay,re.I) else "All India / As stated in notice","source":source,"source_url":str(x.get("source_url","")),"official_url":url,"detected_at":str(x.get("detected_at","")),"review_status":"PENDING_APPROVAL","verification_note":"Auto-detected link only. Verify the original notice and fill vacancy count, qualification, age, fee and last date before publication."})
        existing.add(url)
    if not added:
        print("No new vacancy-related links found; no review PR needed."); return
    current["updated_at"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    current["vacancies"]=current.get("vacancies",[])+added
    # Keep review feed bounded; do not silently delete records.
    json.dump(current,open(OUT,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("Added",len(added),"review candidates. These are NOT published until the PR is reviewed and merged.")
if __name__=="__main__": main()
