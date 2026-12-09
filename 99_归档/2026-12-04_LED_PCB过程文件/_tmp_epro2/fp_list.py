import json,sys
sys.stdout.reconfigure(encoding="utf-8")
prs=json.load(open("recs.json",encoding="utf-8"))
print("n",len(prs))
for t,pid,b in prs:
    print(t, pid, (list(b.keys())[:6] if isinstance(b,dict) else type(b).__name__))
