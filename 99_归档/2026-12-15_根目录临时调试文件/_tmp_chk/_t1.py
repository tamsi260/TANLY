import json,sys,re
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
# find control board doc (PCB 000e899bbf339f4e) records
sec=None; recs=[]
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:].rstrip("|")
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        sec=(bd or {}).get("uuid")
        continue
    if sec=="000e899bbf339f4e":
        recs.append((h,bd))
print("recs",len(recs))
types={}
for h,b in recs: types[h.get("type")]=types.get(h.get("type"),0)+1
print(types)
# find component J_MCU_L and J_MCU_R
for h,b in recs:
    if h.get("type")=="COMPONENT" and isinstance(b,dict) and b.get("attrs",{}).get("Designator") in ("J_MCU_L","J_MCU_R"):
        des=b["attrs"]["Designator"]; fid=h.get("id")
        print("COMP",des,"fid",fid,"x",b.get("x"),"y",b.get("y"),"ang",b.get("angle"))
        pins=[]
        for h2,b2 in recs:
            if h2.get("type")=="PAD" and h2.get("ticket")==h.get("ticket"):
                pass
        # pads reference parent in their body? print body keys sample
