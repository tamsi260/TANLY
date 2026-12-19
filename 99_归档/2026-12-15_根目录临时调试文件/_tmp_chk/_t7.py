import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
sec=None; recs_by={}; at={}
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
        sec=(bd or {}).get("uuid"); recs_by[sec]=[]; continue
    if sec: recs_by[sec].append((h,bd))
    if sec=="000e899bbf339f4e" and h.get("type")=="ATTR" and isinstance(bd,dict):
        at.setdefault(bd.get("parentId"),{})[bd.get("key")]=bd.get("value")
RL="000e899bbf339f4e"
comp={}
for h,b in recs_by[RL]:
    if h.get("type")=="COMPONENT": comp[h["id"]]=b
for cid in ("5cb924e969372c67","bba7f8c957e632d8"):
    a=at.get(cid,{})
    print(cid,"fp",a.get("Footprint"),"des",a.get("Designator"))
    fp=a.get("Footprint")
    pads=[(h,b) for h,b in recs_by.get(fp,[]) if h.get("type")=="PAD"]
    print("  pads",len(pads))
    # pad nets
    pn={}
    for h,b in recs_by[RL]:
        if h.get("type")=="PAD_NET" and cid in h.get("id",""):
            try: arr=json.loads(h["id"])
            except Exception: continue
            pn[arr[2]]=b.get("padNet")
    ci=comp[cid]; ang=ci["angle"]; cx,cy=ci["x"],ci["y"]
    print("  comp",cx,cy,ang)
    arr=[]
    for h,b in pads:
        num=b.get("num"); x=b.get("centerX"); y=b.get("centerY"); pa=b.get("padAngle",0)
        # transform comp -90: (x,y) -> rotate by ang then add center
        th=math.radians(ang)
        X=cx + x*math.cos(th) - y*math.sin(th)
        Y=cy + x*math.sin(th) + y*math.cos(th)
        arr.append((num,X,Y,pn.get(num)))
    arr.sort(key=lambda q:-q[2])
    for q in arr: print("   ",q)
