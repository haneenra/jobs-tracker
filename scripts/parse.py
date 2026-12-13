import json, sys, re, glob, os
seen = {}
for f in sorted(glob.glob(sys.argv[1] + "/pb_*.json")):
    d = json.load(open(f))
    for h in d.get("hits", []):
        i = h.get("id")
        if i in seen: continue
        txt = (h.get("description", {}) or {}).get("text", "") or ""
        low = txt.lower()
        flags = []
        if re.search(r"\benglish\b|engelska", low): flags.append("EN-mentioned")
        if re.search(r"svenska|swedish", low): flags.append("SV-mentioned")
        if re.search(r"arbetstillst|work permit|non-eu|utanför eu|visa", low): flags.append("PERMIT-mentioned")
        if re.search(r"boende|accommodation|housing|personalbostad", low): flags.append("HOUSING")
        if re.search(r"säsong|season", low): flags.append("SEASON")
        langs = [l.get("label") for l in (h.get("must_have", {}) or {}).get("languages", [])]
        nlangs = [l.get("label") for l in (h.get("nice_to_have", {}) or {}).get("languages", [])]
        seen[i] = dict(
            id=i, title=h.get("headline"), employer=(h.get("employer") or {}).get("name"),
            city=(h.get("workplace_address") or {}).get("municipality"),
            region=(h.get("workplace_address") or {}).get("region"),
            salary=h.get("salary_description"), salary_type=(h.get("salary_type") or {}).get("label"),
            deadline=h.get("application_deadline"), pub=h.get("publication_date"),
            vac=h.get("number_of_vacancies"), occ=(h.get("occupation") or {}).get("label"),
            dur=(h.get("duration") or {}).get("label"), wt=(h.get("working_hours_type") or {}).get("label"),
            must_lang=langs, nice_lang=nlangs, flags=flags,
            url=f"https://arbetsformedlingen.se/platsbanken/annonser/{i}",
            ext=(h.get("application_details") or {}).get("url"),
            snippet=re.sub(r"\s+"," ",txt)[:300],
        )
rows = list(seen.values())
print(len(rows), "unique")
json.dump(rows, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
# Print interesting ones: EN-mentioned or housing or season or in resort regions
for r in rows:
    if "EN-mentioned" in r["flags"] or "HOUSING" in r["flags"] or "PERMIT-mentioned" in r["flags"] or r["city"] in ("Åre","Malung-Sälen","Härjedalen","Berg","Kiruna","Gotland","Borgholm","Strömstad","Sotenäs","Tanum","Arjeplog","Jokkmokk","Älvdalen"):
        print("----")
        for k in ("id","title","employer","city","region","occ","salary","salary_type","deadline","pub","vac","dur","wt","must_lang","nice_lang","flags","url","ext"):
            print(f"{k}: {r[k]}")
        print("snippet:", r["snippet"])
