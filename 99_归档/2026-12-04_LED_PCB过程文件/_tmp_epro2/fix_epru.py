import json,sys,zipfile,random,shutil,os
sys.stdout.reconfigure(encoding="utf-8")
SRC=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04.epro2"
EPRU=r"x\LED驱动板.epru"
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
ORIG=json.load(open("full_dump.json",encoding="utf-8-sig"))
DES={c["id"]:c["des"] for c in ORIG["comps"]}
REV=["D1","D2","D5","D6","D7","D8","D9","D10","D11","D12","D15","D16"]
REVIDS={c["id"] for c in ORIG["comps"] if c["des"] in REV}
raw=open(EPRU,encoding="utf-8-sig").read().split("\n")
recs=[]
for i,l in enumerate(raw):
    if not l.strip(): recs.append(None); continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
    recs.append([json.loads(h), json.loads(bt) if bt not in ("","|") else {}])
maxt=max(r[0].get("ticket",0) for r in recs if r)
DROP_LINE={"7a46b304ff5154c8","e21da1fc84deb409","8771d4a0","3ad65a81","346edd59","575f224f"}
changed=0
for r in recs:
    if not r: continue
    h,b=r
    t=h.get("type")
    if t=="COMPONENT" and h["id"] in REVIDS:
        b["angle"]=(b["angle"]+180)%360; changed+=1
# swap PAD_NET 1<->3
pn={}
for r in recs:
    if not r: continue
    h,b=r
    if h.get("type")=="PAD_NET":
        k=json.loads(h["id"]); pn[(k[1],k[2])]=b
for cid in REVIDS:
    a=pn.get((cid,"1")); c=pn.get((cid,"3"))
    if a and c:
        a["padNet"],c["padNet"]=c["padNet"],a["padNet"]; changed+=1
# delete lines
nd=0
for i,r in enumerate(recs):
    if not r: continue
    if r[0].get("type")=="LINE" and any(r[0]["id"].startswith(p) for p in DROP_LINE):
        # only near J1 area
        b=r[1]
        if b.get("netName") and 2200<=max(b.get("startX",0),b.get("endX",0))<=2520 and 1650<=min(b.get("startY",0),b.get("endY",0))<=2350:
            recs[i]=None; nd+=1
print("dropped lines",nd)
# modify endpoints
for r in recs:
    if not r: continue
    h,b=r
    if h.get("type")!="LINE" or not b.get("netName"): continue
    if h["id"].startswith("8e4f7bcd"): b["endX"],b["endY"]=2350.0,2000.0
    if h["id"].startswith("361dedfd"): b["endX"],b["endY"]=2360.0,1760.0
# vias: delete orphan (2389.64,1948.7), move (2361.77,1722.4)->(2360,1760)
nv=0; moved=0
for i,r in enumerate(recs):
    if not r: continue
    h,b=r
    if h.get("type")!="VIA": continue
    if abs(b["centerX"]-2389.64)<0.6 and abs(b["centerY"]-1948.7)<0.6:
        recs[i]=None; nv+=1
    elif abs(b["centerX"]-2361.77)<0.6 and abs(b["centerY"]-1722.4)<0.6:
        b["centerX"],b["centerY"]=2360.0,1760.0; moved+=1
print("vias deleted",nv,"moved",moved)
# new records inserted at end of PCB doc
def lin(net,lay,x1,y1,x2,y2,w):
    global maxt
    maxt+=1
    hid="%016x"%random.getrandbits(64)
    h={"type":"LINE","ticket":maxt,"id":hid}
    b={"partitionId":"","groupId":0,"netName":net,"layerId":lay,"startX":x1,"startY":y1,"endX":x2,"endY":y2,"width":w,"locked":False,"zIndex":-1}
    return h,b
def via(net,x,y,hole=12,pad=24):
    global maxt
    maxt+=1
    h={"type":"VIA","ticket":maxt,"id":"%016x"%random.getrandbits(64)}
    b={"partitionId":"","groupId":0,"netName":net,"ruleName":"","centerX":x,"centerY":y,"holeDiameter":hole,"viaDiameter":pad,"viaType":"NORMAL","topSolderExpansion":None,"bottomSolderExpansion":None,"locked":False,"unusedInnerLayers":[],"propagationDelay":0}
    return h,b
NEW=[]
V=[(2400.0,1724.4),(2340.0,1724.4),(2330.0,1960.0),(2303.98,1964.93)]
for i in range(len(V)-1): NEW.append(lin("V_COM",2,V[i][0],V[i][1],V[i+1][0],V[i+1][1],15))
NEW.append(via("V_COM",2400.0,1724.4))
NEW.append(lin("CH6_MID",1,2350.0,2000.0,2400.0,2000.0,11))
NEW.append(lin("CH6_MID",2,2400.0,2000.0,2391.85,2029.98,11))
NEW.append(via("CH6_MID",2400.0,2000.0))
NEW.append(lin("CH3_MID",2,2360.0,1760.0,2396.39,1774.59,11))
# find PCB doc range
pcb=-1;nxt=len(recs)
for i,r in enumerate(recs):
    if r and r[0].get("type")=="DOCHEAD":
        if pcb>=0: nxt=i; break
        if r[1].get("docType")=="PCB": pcb=i
print("pcb doc at",pcb,"next doc",nxt)
out=[]
for r in recs:
    if r is None: out.append(""); continue
    h,b=r
    out.append(json.dumps(h,separators=(",",":"),ensure_ascii=False)+"||"+json.dumps(b,separators=(",",":"),ensure_ascii=False)+"|")
ins=[]
for h,b in NEW:
    ins.append(json.dumps(h,separators=(",",":"),ensure_ascii=False)+"||"+json.dumps(b,separators=(",",":"),ensure_ascii=False)+"|")
out[nxt:nxt]=ins
res="\n".join(out)
# mounting pads 110->118 in PCB PAD records
res=res.replace('"padType":"ELLIPSE","width":110,"height":110','"padType":"ELLIPSE","width":118,"height":118')
open("LED驱动板_fixed.epru","w",encoding="utf-8",newline="\n").write(res)
print("records out",len(out),"bytes",len(res))
