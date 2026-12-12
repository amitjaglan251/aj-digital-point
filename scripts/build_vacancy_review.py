#!/usr/bin/env python3
"""Build a conservative, human-review vacancy feed from detected official links."""
import json, re, os, hashlib
from datetime import datetime, timezone
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTO=os.path.join(ROOT,"auto-updates.json")
OUT=os.path.join(ROOT,"data","approved-vacancies.json")

# Only specific recruitment language is eligible. Generic page-change events,
# admissions/results/schemes and ordinary administrative notices are excluded.
JOB=re.compile(r"(recruitment|vacanc(?:y|ies)|career|job(?:s)?|employment|apprentice(?:ship)?|hiring|advertisement|staff.?selection|selection.?post|apply.?online|walk.?in.?interview|interview|engagement|constable|sub.?inspector|teacher|teaching|faculty|professor|lecturer|tgt|pgt|prt|nurs(?:e|ing)|paramedical|medical.?officer|junior.?engineer|lineman|forest.?guard|fireman|anganwadi|patwari|lekhpal|clerk|driver)",re.I)
SKIP=re.compile(r"(admission|counselling|counseling|result|answer.?key|date.?sheet|exam.?schedule|scholarship|auction|quotation|tender|annual.?confidential|updating.?mis)",re.I)
GENERIC=re.compile(r"^(official source page updated|home|latest news|notice|notifications|advertisements?|recruitment|careers?)\s*[:\-–]?.*$",re.I)
STATE_PATTERNS=[
(r"andhra|apspsc|andhra pradesh","Andhra Pradesh"),(r"arunachal","Arunachal Pradesh"),
(r"assam|apsc","Assam"),(r"bihar|bpsc","Bihar"),(r"chhattisgarh|cgpsc","Chhattisgarh"),
(r"goa","Goa"),(r"gujarat|gpsc","Gujarat"),(r"haryana|hssc|hpsc","Haryana"),
(r"himachal|hppsc","Himachal Pradesh"),(r"jharkhand|jpsc","Jharkhand"),
(r"karnataka|kpsc","Karnataka"),(r"kerala|keralapsc","Kerala"),
(r"madhya pradesh|mppsc","Madhya Pradesh"),(r"maharashtra|mpsc","Maharashtra"),
(r"manipur","Manipur"),(r"meghalaya","Meghalaya"),(r"mizoram","Mizoram"),
(r"nagaland","Nagaland"),(r"odisha|opsc","Odisha"),(r"punjab|ppsc","Punjab"),
(r"rajasthan|rpsc","Rajasthan"),(r"sikkim","Sikkim"),(r"tamil nadu|tnpsc","Tamil Nadu"),
(r"telangana|tgpsc|tspsc","Telangana"),(r"tripura|tpsc","Tripura"),
(r"uttar pradesh|uppsc","Uttar Pradesh"),(r"uttarakhand|ukpsc","Uttarakhand"),
(r"west bengal|wbpsc","West Bengal"),(r"jammu|jkpsc","Jammu and Kashmir"),
(r"ladakh","Ladakh"),(r"delhi|dsssb","Delhi"),(r"chandigarh","Chandigarh"),
(r"puducherry","Puducherry"),(r"andaman","Andaman and Nicobar Islands"),
(r"lakshadweep","Lakshadweep"),(r"dadra|daman|diu|ddd","Dadra and Nagar Haveli and Daman and Diu")]
def detect_state(value):
    for pattern,state in STATE_PATTERNS:
        if re.search(pattern,value,re.I): return state
    return "All India / As stated in notice"

HARYANA_DISTRICTS = [
    "Ambala","Bhiwani","Charkhi Dadri","Faridabad","Fatehabad","Gurugram",
    "Hisar","Jhajjar","Jind","Kaithal","Karnal","Kurukshetra","Mahendragarh",
    "Nuh","Palwal","Panchkula","Panipat","Rewari","Rohtak","Sirsa","Sonipat","Yamunanagar"
]
def detect_district(value, state):
    if state != "Haryana": return None
    text = str(value or "")
    aliases = {"Gurugram": r"gurugram|gurgaon", "Nuh": r"\\bnuh\\b|mewat"}
    for district in HARYANA_DISTRICTS:
        pattern = aliases.get(district, r"\\b" + re.escape(district) + r"\\b")
        if re.search(pattern, text, re.I): return district
    return None

def main():
    if not os.path.exists(AUTO):
        print("auto-updates.json not found; nothing to propose"); return
    with open(AUTO,encoding="utf-8") as f: payload=json.load(f)
    try:
        with open(OUT,encoding="utf-8") as f: current=json.load(f)
    except (FileNotFoundError,json.JSONDecodeError):
        current={"schema_version":2,"approval_policy":"Only human-reviewed entries are published.","vacancies":[]}
    existing={x.get("official_url") or x.get("url") for x in current.get("vacancies",[])}
    leads=payload.get("all_updates",payload.get("updates",[]))
    added=[]
    for x in leads:
        title=str(x.get("title","")).strip()
        url=str(x.get("url","")).strip()
        source=str(x.get("source","")).strip()
        source_url=str(x.get("source_url","")).strip()
        category=str(x.get("category","")).strip()
        if not title or not url.startswith("https://") or url in existing: continue
        if x.get("type")=="page-change" or (source_url and url.rstrip("/") == source_url.rstrip("/")): continue
        hay=" ".join([title,category,source,url])
        if not JOB.search(hay) or SKIP.search(title) or GENERIC.fullmatch(title): continue
        state=detect_state(hay)
        private=bool(re.search(r"(private.?sector|private.?company|indeed|naukri|foundit)",hay,re.I))
        ident=hashlib.sha256(url.encode()).hexdigest()[:16]
        added.append({
          "id":ident,"title":title,
          "category":"Private Jobs" if private else ("State Government Recruitment" if state!="All India / As stated in notice" else category or "Government Recruitment"),
          "state":state,"district":detect_district(hay, state),"source":source,"source_url":source_url,"official_url":url,
          "detected_at":str(x.get("detected_at","")),
          "vacancy_count":None,"qualification":None,"age_limit":None,"application_fee":None,
          "application_start_date":None,"last_date":None,"apply_online_url":None,"official_notification_pdf":None,
          "review_status":"PENDING_APPROVAL",
          "verification_note":"केवल official link detect हुआ है। मूल notification पढ़कर सभी विवरण भरें; उपलब्ध न होने पर खाली छोड़ें। अभी verified या published नहीं है।"
        })
        existing.add(url)
    if not added:
        print("No specific recruitment links found; no review candidates added."); return
    current["schema_version"]=2
    current["updated_at"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    current.setdefault("approval_policy","Only human-reviewed entries are published.")
    current["vacancies"]=current.get("vacancies",[])+added
    with open(OUT,"w",encoding="utf-8") as f: json.dump(current,f,ensure_ascii=False,indent=2)
    print("Added",len(added),"specific recruitment review candidates. Details remain blank until verified from the official notification.")
if __name__=="__main__": main()
