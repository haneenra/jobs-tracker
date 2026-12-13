import json, glob, re, sys
from datetime import date
today = "2026-12-13"
seen = {}
for f in glob.glob("raw/pb_*.json"):
    for h in json.load(open(f)).get("hits", []):
        seen[h["id"]] = h
emp_pat = re.compile(sys.argv[1], re.I)
occ_pat = re.compile(r"servit|restaurangbitr|bartend|hovm|kallsk|servis|café|cafe|barista|frukost|hotell|hotel|restaurang|F&B|waiter|waitress|service|kök|disk", re.I)
out=[]
for h in seen.values():
    emp=(h.get("employer") or {}).get("name") or ""
    title=h.get("headline") or ""
    txt=((h.get("description") or {}).get("text") or "")
    dl=(h.get("application_deadline") or "")[:10]
    if dl and dl < today: continue
    city=(h.get("workplace_address") or {}).get("municipality") or ""
    if emp_pat.search(emp) or emp_pat.search(title) or emp_pat.search(city) or emp_pat.search(txt[:200]):
        if not (occ_pat.search(title) or occ_pat.search((h.get("occupation") or {}).get("label") or "")): continue
        low=txt.lower()
        fl=[]
        if re.search(r"\benglish\b|engelska", low): fl.append("EN")
        if re.search(r"svenska|swedish", low): fl.append("SV")
        if re.search(r"arbetstillst|work permit|non-eu|utanför eu|eu-medborg|eu citizen", low): fl.append("PERMIT")
        if re.search(r"boende|accommodation|housing|personalbostad", low): fl.append("HOUSING")
        ml=[l.get("label") for l in (h.get("must_have") or {}).get("languages",[])]
        out.append((h.get("publication_date","")[:10], h["id"], title, emp, city, (h.get("occupation") or {}).get("label"), dl, (h.get("working_hours_type") or {}).get("label"), (h.get("duration") or {}).get("label"), h.get("salary_description"), ml, fl, (h.get("application_details") or {}).get("url")))
for o in sorted(out, reverse=True):
    print(" | ".join(str(x) for x in o))
print(len(out))
