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
STATE_PATTERNS = [
    (r"andhra|apspsc|andhra pradesh", "Andhra Pradesh"), (r"arunachal", "Arunachal Pradesh"),
    (r"assam|apsc", "Assam"), (r"bihar|bpsc", "Bihar"), (r"chhattisgarh|cgpsc", "Chhattisgarh"),
    (r"goa", "Goa"), (r"gujarat|gpsc", "Gujarat"), (r"haryana|hssc|hpsc", "Haryana"),
    (r"himachal|hppsc", "Himachal Pradesh"), (r"jharkhand|jpsc", "Jharkhand"),
    (r"karnataka|kpsc", "Karnataka"), (r"kerala|keralapsc", "Kerala"),
    (r"madhya pradesh|mppsc", "Madhya Pradesh"), (r"maharashtra|mpsc", "Maharashtra"),
    (r"manipur", "Manipur"), (r"meghalaya", "Meghalaya"), (r"mizoram", "Mizoram"),
    (r"nagaland", "Nagaland"), (r"odisha|opsc", "Odisha"), (r"punjab|ppsc", "Punjab"),
    (r"rajasthan|rpsc", "Rajasthan"), (r"sikkim", "Sikkim"), (r"tamil nadu|tnpsc", "Tamil Nadu"),
    (r"telangana|tgpsc|tspsc", "Telangana"), (r"tripura|tpsc", "Tripura"),
    (r"uttar pradesh|uppsc", "Uttar Pradesh"), (r"uttarakhand|ukpsc", "Uttarakhand"),
    (r"west bengal|wbpsc", "West Bengal"), (r"jammu|jkpsc", "Jammu and Kashmir"),
    (r"ladakh", "Ladakh"), (r"delhi|dsssb", "Delhi"), (r"chandigarh", "Chandigarh"),
    (r"puducherry", "Puducherry"), (r"andaman", "Andaman and Nicobar Islands"),
    (r"lakshadweep", "Lakshadweep"), (r"dadra|daman|diu|ddd", "Dadra and Nagar Haveli and Daman and Diu"),
]
def detect_state(text):
    for pattern, state in STATE_PATTERNS:
        if re.search(pattern, text, re.I):
            return state
    return "All India / As stated in notice"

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
        private=bool(re.search(r"(private.?sector|private.?company|indeed|naukri|foundit)",hay,re.I))
        ident=hashlib.sha256(url.encode()).hexdigest()[:16]
        added.append({"id":ident,"title":title,"category":"Private Jobs" if private else ("State Government Recruitment" if detect_state(" ".join([hay,url])) != "All India / As stated in notice" else category or "Government / Recruitment Notice"),"state":detect_state(" ".join([hay,url])),"source":source,"source_url":str(x.get("source_url","")),"official_url":url,"detected_at":str(x.get("detected_at","")),"review_status":"PENDING_APPROVAL","verification_note":"Auto-detected link only. Verify the original notice and fill vacancy count, qualification, age, fee and last date before publication."})
        existing.add(url)
    if not added:
        print("No new vacancy-related links found; no review PR needed."); return
    current["updated_at"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    current["vacancies"]=current.get("vacancies",[])+added
    # Keep review feed bounded; do not silently delete records.
    json.dump(current,open(OUT,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("Added",len(added),"review candidates. These are NOT published until the PR is reviewed and merged.")
if __name__=="__main__": main()
