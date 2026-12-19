import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk2\LED驱动板-3_.epru"
docs={}; cur=None
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    if cur: docs[cur]["recs"].append((h.get("type"),h,bd))
CB="000e899bbf339f4e"; recs=docs[CB]["recs"]
fps={u:d for u,d in docs.items() if d["head"].get("docType")=="FOOTPRINT"}
fpp={u:{h.get("id"):bd for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)} for u,d in fps.items()}
comps={}; desig={}; fpof={}
for t,h,bd in recs:
    if t=="COMPONENT": comps[h.get("id")]=bd
    elif t=="ATTR" and isinstance(bd,dict):
        if bd.get("key")=="Designator": desig[bd["parentId"]]=bd.get("value")
        elif bd.get("key")=="Footprint": fpof[bd["parentId"]]=bd.get("value")
padnet={}
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str): hid=json.loads(hid)
        padnet[(hid[1],hid[2],hid[3])]=bd.get("padNet")
import math
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
for target in ("J_MCU_L","J_MCU_R"):
    for cid,c in comps.items():
        if desig.get(cid)!=target: continue
        print(target,"comp",cid,"pos",round(c["x"],1),round(c["y"],1),"angle",c.get("angle"))
        fp=fpof.get(cid)
        for pid,bd in fpp[fp].items():
            lx,ly=bd.get("centerX",0),bd.get("centerY",0); wx,wy=rot(lx,ly,c.get("angle",0))
            net=padnet.get((cid,bd.get("num"),pid),"")
            print("  pin",bd.get("num"),"y",round(c["y"]+wy,1),"x",round(c["x"]+wx,1),"net",net)
