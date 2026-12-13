import json, glob, re, sys
today="2026-12-13"
seen={}
for f in glob.glob("raw/pb*.json"):
    for h in json.load(open(f)).get("hits",[]): seen[h["id"]]=h
ids=sys.argv[1].split(",") if len(sys.argv)>1 and sys.argv[1] else []
def show(h):
    txt=re.sub(r"\s+"," ",(h.get("description") or {}).get("text") or "")
    print("="*100)
    print(h["id"], "|", h.get("headline"), "|", (h.get("employer") or {}).get("name"), "|", (h.get("workplace_address") or {}).get("municipality"), "| occ:", (h.get("occupation") or {}).get("label"))
    print("pub:", h.get("publication_date","")[:10], "deadline:", (h.get("application_deadline") or "")[:10], "| vac:", h.get("number_of_vacancies"), "|", (h.get("working_hours_type") or {}).get("label"), "|", (h.get("duration") or {}).get("label"), "| salary:", h.get("salary_description"), "|", (h.get("salary_type") or {}).get("label"))
    print("must_lang:", [l["label"] for l in (h.get("must_have") or {}).get("languages",[])], "nice_lang:", [l["label"] for l in (h.get("nice_to_have") or {}).get("languages",[])], "must_exp:", [l["label"] for l in (h.get("must_have") or {}).get("work_experiences",[])])
    print("url: https://arbetsformedlingen.se/platsbanken/annonser/%s | ext: %s | email: %s" % (h["id"], (h.get("application_details") or {}).get("url"), (h.get("application_details") or {}).get("email")))
    # key sentences
    sents=re.split(r"(?<=[.!?])\s+", txt)
    keys=[s for s in sents if re.search(r"english|engelska|svenska|swedish|språk|language|arbetstillstånd|work permit|eu[- ]|visa|boende|accommodation|housing|lön|salary|kollektivavtal|erfarenhet|experience|säsong|season|period|\d{4}", s, re.I)]
    for s in keys[:14]: print("  -", s[:260])
if ids:
    for i in ids:
        if i in seen: show(seen[i])
        else: print("MISSING", i)
else:
    # candidate pool: waiter/restaurant occupations, open, EN-mentioned, not resort (already shown)
    for h in sorted(seen.values(), key=lambda h: h.get("publication_date",""), reverse=True):
        dl=(h.get("application_deadline") or "")[:10]
        if dl and dl<today: continue
        occ=(h.get("occupation") or {}).get("label") or ""
        if not re.search(r"servit|restaurangbitr|bartend|hovm|frukost|café|kafé|barista|servis", occ+h.get("headline",""), re.I): continue
        txt=((h.get("description") or {}).get("text") or "").lower()
        if not re.search(r"\benglish\b|engelska", txt): continue
        show(h)
