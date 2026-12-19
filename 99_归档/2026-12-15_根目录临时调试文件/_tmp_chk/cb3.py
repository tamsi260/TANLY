import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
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
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
pads=[]
for cid,c in comps.items():
    fp=fpof.get(cid)
    if fp not in fpp: continue
    for pid,bd in fpp[fp].items():
        lx,ly=bd.get("centerX",0),bd.get("centerY",0); wx,wy=rot(lx,ly,c.get("angle",0))
        dp=bd.get("defaultPad") or {}
        pads.append({"comp":cid,"des":desig.get(cid,"?"),"num":bd.get("num"),"x":c["x"]+wx,"y":c["y"]+wy,
                     "w":dp.get("width",0),"h":dp.get("height",0),"ang":c.get("angle",0)+bd.get("padAngle",0),
                     "layer":bd.get("layerId"),"net":padnet.get((cid,bd.get("num"),pid),"")})
lines=[bd for t,h,bd in recs if t=="LINE" and isinstance(bd,dict) and "netName" in bd]
vias=[bd for t,h,bd in recs if t=="VIA" and isinstance(bd,dict)]
print("pads",len(pads),"lines",len(lines),"vias",len(vias))
print("=== U4, U5, RPD4, U3 pads")
for q in pads:
    if q["des"] in ("U4","U5","U6","RPD4","U3","R3"):
        print(f"  {q['des']:5s} pin{q['num']:>3} ({q['x']:7.1f},{q['y']:7.1f}) layer{q['layer']} {q['w']}x{q['h']} ang{q['ang']} net={q['net']}")
json.dump({"pads":pads,"lines":lines,"vias":vias,
           "pour":[bd for t,h,bd in recs if t=="POUR"],
           "poly":[bd for t,h,bd in recs if t=="POLY"]},
          open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json","w",encoding="utf-8"))
print("poly",[ (bd.get("layerId"),bd.get("path")) for t,h,bd in recs if t=="POLY" for bd in [bd] ])
print("pour",[(bd.get("netName"),bd.get("layerId"),bd.get("path")) for t,h,bd in recs if t=="POUR"])
