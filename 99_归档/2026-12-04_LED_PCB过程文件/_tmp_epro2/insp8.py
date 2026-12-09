import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def hdr(l): return json.loads(l.split("||",1)[0])
c=collections.Counter()
for l in lines:
    try: c[hdr(l).get("type")]+=1
    except Exception: pass
print("TOTAL",sum(c.values()))
print(c.most_common(40))
