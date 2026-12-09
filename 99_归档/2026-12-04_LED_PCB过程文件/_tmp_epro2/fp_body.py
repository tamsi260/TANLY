import json,sys
sys.stdout.reconfigure(encoding="utf-8")
prs=json.load(open("recs.json",encoding="utf-8"))
for t,pid,b in prs:
    if t=="FOOTPRINT" and str(pid).startswith("f9f92af3"):
        print("id",pid)
        print("body keys", list(b.keys()) if isinstance(b,dict) else type(b))
        print(json.dumps(b,ensure_ascii=False)[:1500])
        break
