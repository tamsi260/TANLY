import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"; sec=None; recs_by={}; at={}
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
    if h.get("type")=="DOCHEAD": sec=(bd or {}).get("uuid"); recs_by[sec]=[]; continue
    if sec: recs_by[sec].append((h,bd))
    if sec=="000e899bbf339f4e" and h.get("type")=="ATTR" and isinstance(bd,dict):
        at.setdefault(bd.get("parentId"),{})[bd.get("key")]=bd.get("value")
RL="000e899bbf339f4e"
comps={}
for h,b in recs_by[RL]:
    if h.get("type")=="COMPONENT": comps[h["id"]]=b
cid2des={cid:a.get("Designator") for cid,a in at.items() if a.get("Designator")}
pads={}
for h,b in recs_by[RL]:
    if h.get("type")=="PAD_NET":
        try: arr=json.loads(h["id"])
        except Exception: continue
        cid,num=arr[1],arr[2]
        pads.setdefault(cid2des.get(cid,cid),{})[num]=b.get("padNet")
for d in sorted(pads):
    if d.startswith(("R","U4","U5","U6","U3")) or d in ("R3","R1","R2","RPD1","RPD2","RPD3","RPD4","RPD5","RPD6","RPD7"):
        print(d, {k:v for k,v in sorted(pads[d].items(), key=lambda x:(len(x[0]),x[0]))})
