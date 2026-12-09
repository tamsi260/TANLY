import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
raw=open("LED驱动板_fixed.epru",encoding="utf-8-sig").read().split("\n")
recs=[]
for l in raw:
    if not l.strip(): continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
    recs.append((json.loads(h),json.loads(bt) if bt not in ("","|") else {}))
c=collections.Counter(h["type"] for h,b in recs)
print({k:c[k] for k in ("LINE","VIA","PAD_NET","COMPONENT","POUR","DOCHEAD","PAD")})
pn={}
for h,b in recs:
    if h["type"]=="PAD_NET":
        k=json.loads(h["id"]); pn[(k[1],k[2])]=b["padNet"]
comps={}
for h,b in recs:
    if h["type"]=="COMPONENT": comps[h["id"]]=b
ORIG=json.load(open("full_dump.json",encoding="utf-8-sig"))
for cc in ORIG["comps"]:
    cid=cc["id"]
    if cid in comps:
        p1=pn.get((cid,"1")); p3=pn.get((cid,"3"))
        print(cc["des"], "angle",comps[cid].get("angle"), "p1",p1,"p3",p3)
