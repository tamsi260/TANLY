import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def bd(l): return json.loads(l.split("||",1)[1].rstrip("|"))
c=0
for l in lines:
    if not l.startswith('{"type":"LINE"'): continue
    b=bd(l)
    if "netName" in b or "layerId" in b:
        print(l.split("||",1)[0]); print(json.dumps(b,ensure_ascii=False)[:500]); c+=1
        if c>=3: break
