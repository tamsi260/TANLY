import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("full_dump.json",encoding="utf-8-sig"))
print("keys",list(d.keys()))
comps=d.get("comps") or d.get("components")
print(json.dumps(comps[0],ensure_ascii=False)[:900] if comps else "no comps")
