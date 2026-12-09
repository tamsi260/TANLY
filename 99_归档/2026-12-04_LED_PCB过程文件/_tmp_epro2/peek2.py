import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump.json",encoding="utf-8-sig"))
print(json.dumps(D["lines"][0],ensure_ascii=False))
print(json.dumps(D["vias"][0],ensure_ascii=False))
print(json.dumps(D["standalonePads"][0],ensure_ascii=False)[:300])
c=[x for x in D["comps"] if x["des"]=="D1"][0]
print(json.dumps(c["pins"][0],ensure_ascii=False)[:500])
print(json.dumps({k:v for k,v in c.items() if k!="pins"},ensure_ascii=False)[:400])
