import json,sys,math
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
    if h.get("type")=="DOCHEAD":
        cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    if cur is None: continue
    docs[cur]["recs"].append((h.get("type"),h,bd))
LB="4c85113f2f6b52e8"
recs=docs[LB]["recs"]
fps={u:d for u,d in docs.items() if d["head"].get("docType")=="FOOTPRINT"}
fppads={u:{h.get("id"):(h,bd) for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)} for u,d in fps.items()}
comps={}; comp_order=[]
padnet={}
for t,h,bd in recs:
    if t=="COMPONENT":
        cid=h.get("id"); comps[cid]=bd; comp_order.append(cid)
    elif t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str):
            try: hid=json.loads(hid)
            except Exception: hid=[hid]
        padnet[(hid[1],hid[2],hid[3])]=bd.get("padNet")
# map comp -> footprint via padnet prims
def comp_fp(cid):
    prims={k[2] for k in padnet if k[0]==cid}
    cand=[u for u,pm in fppads.items() if prims and prims<=set(pm.keys())]
    return cand[0] if cand else None
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
def comp_name(cid):
    try:
        dn=json.loads(comps[cid]["attrs"].get("DeviceName","{}")).get("name","?")
    except Exception: dn="?"
    return dn
# collect pads/leds
allpads=[]
for cid in comp_order:
    c=comps[cid]; fp=comp_fp(cid)
    if fp is None: print("NOFP",cid); continue
    for pid,(h,bd) in fppads[fp].items():
        lx,ly=bd.get("centerX",0),bd.get("centerY",0)
        wx,wy=rot(lx,ly,c.get("angle",0)); px,py=c["x"]+wx,c["y"]+wy
        net=padnet.get((cid,bd.get("num"),pid),"")
        dp=bd.get("defaultPad") or {}
        allpads.append({"comp":cid,"num":bd.get("num"),"x":px,"y":py,"w":dp.get("width",0),"h":dp.get("height",0),
                        "ang":c.get("angle",0),"layer":bd.get("layerId"),"net":net,"name":comp_name(cid)})
stand=[(t,h,bd) for t,h,bd in recs if t=="PAD" and isinstance(bd,dict)]
print("=== LED polarity (angle, pad1 net, pad3 net, pos)")
for cid in comp_order:
    nm=comp_name(cid)
    if not nm.startswith("L1C"): continue
    ps=[q for q in allpads if q["comp"]==cid]
    d={q["num"]:q for q in ps}
    print(f"  {nm:22s} ang={comps[cid].get('angle'):>3}  p1={d.get('1',{}).get('net','?'):<8} p3={d.get('3',{}).get('net','?'):<8} @({comps[cid]['x']:.2f},{comps[cid]['y']:.2f})")
j1=[cid for cid in comp_order if comp_name(cid).startswith("WAFER")]
print(" J1:",[(comps[c]["x"],comps[c]["y"],comps[c]["angle"]) for c in j1])
print("=== board edge overhang (r>787.4) for pads and standalone pads")
for q in allpads:
    r=math.hypot(q["x"]-2000,q["y"]-2000)
    if r>787.4-80: print(f"  comp {q['name'][:18]} pad{q['num']} ({q['x']:.1f},{q['y']:.1f}) r={r:.1f} thin={q['w']}x{q['h']} ang={q['ang']}")
for t,h,bd in stand:
    r=math.hypot(bd["centerX"]-2000,bd["centerY"]-2000)
    dp=bd.get("defaultPad") or {}
    print("  standalone",bd.get("num"),(bd["centerX"],bd["centerY"]),"r=",round(r,1),"size",dp.get("width"),dp.get("height"),"hole",bd.get("hole"),"layer",bd.get("layerId"))
print("=== tracks/vias near edge")
for t,h,bd in recs:
    if t=="LINE" and isinstance(bd,dict) and bd.get("netName"):
        for x,y in ((bd["startX"],bd["startY"]),(bd["endX"],bd["endY"])):
            r=math.hypot(x-2000,y-2000)
            if r>740:
                print("  track",bd["netName"],"layer",bd.get("layerId"),"w",bd.get("width"),"pt",(round(x,1),round(y,1)),"r",round(r,1)); break
    if t=="VIA" and isinstance(bd,dict):
        r=math.hypot(bd["centerX"]-2000,bd["centerY"]-2000)
        if r>740: print("  via",bd["netName"],(round(bd["centerX"],1),round(bd["centerY"],1)),"r",round(r,1))
# save for geometry step
json.dump({"pads":allpads,"lines":[bd for t,h,bd in recs if t=="LINE" and isinstance(bd,dict) and "netName" in bd and bd.get("layerId") in (1,2)],
           "vias":[bd for t,h,bd in recs if t=="VIA" and isinstance(bd,dict)]},open(r"E:\比赛\挑战杯\_tmp_chk\lb3_geom.json","w",encoding="utf-8"))
print("saved pads",len(allpads))
