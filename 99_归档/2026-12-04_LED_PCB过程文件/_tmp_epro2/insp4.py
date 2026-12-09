import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def bd(l): return json.loads(l.split("||",1)[1].rstrip("|"))
seen={}
for l in lines:
    h=l.split("||",1)[0]
    t=json.loads(h).get("type")
    if t in ("TRACK","VIA","PAD","TEXT","POLY","POUR","COMPONENT","PAD_NET") and t not in seen:
        b=bd(l); seen[t]=1
        print("=== ",t)
        print(l.split("||",1)[0])
        print(json.dumps(b,ensure_ascii=False)[:800])
