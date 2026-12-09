import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
trk=[];via=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if hd.get("type")=="LINE" and "netName" in bd:
        trk.append(dict(x1=bd["startX"],y1=bd["startY"],x2=bd["endX"],y2=bd["endY"],r=bd["width"]/2.0,lay=bd["layerId"],net=bd["netName"],id=hd["id"]))
    elif hd.get("type")=="VIA":
        via.append(dict(x=bd["centerX"],y=bd["centerY"],r=bd["viaDiameter"]/2.0,net=bd["netName"],id=hd["id"],hole=bd["holeDiameter"]/2.0))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]; pads.append(dict(x=p["x"],y=p["y"],rx=sh[1]/2.0,ry=sh[2]/2.0,rot=p["rot"],lay=p["layer"],net=p["net"],tag=c["des"]+"."+p["num"]))
for p in D["standalonePads"]:
    if p.get("metal"): pads.append(dict(x=p["x"],y=p["y"],rx=p["shape"][1]/2.0,ry=p["shape"][2]/2.0,rot=p["rot"],lay=p["layer"],net=p["net"],tag=p["num"]))
def dseg(px,py,b):
    dx,dy=b["x2"]-b["x1"],b["y2"]-b["y1"]; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-b["x1"])*dx+(py-b["y1"])*dy)/L2))
    return math.hypot(px-(b["x1"]+t*dx),py-(b["y1"]+t*dy))
def dsegs(a,b):
    best=1e9
    for k in range(21):
        t=k/20.0; best=min(best,dseg(a["x1"]+(a["x2"]-a["x1"])*t,a["y1"]+(a["y2"]-a["y1"])*t,b))
    for k in range(21):
        t=k/20.0; best=min(best,dseg(b["x1"]+(b["x2"]-b["x1"])*t,b["y1"]+(b["y2"]-b["y1"])*t,a))
    return best
def drect(px,py,p):
    a=math.radians(-p["rot"]); c,s=math.cos(a),math.sin(a)
    dx,dy=px-p["x"],py-p["y"]
    lx=dx*c-dy*s; ly=dx*s+dy*c
    return math.hypot(max(abs(lx)-p["rx"],0),max(abs(ly)-p["ry"],0))
def dsegrect(a,p):
    best=1e9
    for k in range(21):
        t=k/20.0
        best=min(best,drect(a["x1"]+(a["x2"]-a["x1"])*t,a["y1"]+(a["y2"]-a["y1"])*t,p))
    return best
V=[]
# 1 trk-trk
for i in range(len(trk)):
    a=trk[i]
    for j in range(i+1,len(trk)):
        b=trk[j]
        if a["lay"]!=b["lay"] or a["net"]==b["net"]: continue
        if abs(a["x1"]-b["x1"])>400 and abs(a["x2"]-b["x2"])>400: continue
        g=dsegs(a,b)-a["r"]-b["r"]
        if g<6.0: V.append((round(g,2),"T-T",a["net"],b["net"],a["id"][:8],b["id"][:8]))
# 2 trk-via
for a in trk:
    for v in via:
        if a["net"]==v["net"]: continue
        g=dseg(v["x"],v["y"],a)-a["r"]-v["r"]
        if g<6.0: V.append((round(g,2),"T-V",a["net"],v["net"],a["id"][:8],v["id"][:8]))
# 3 trk-pad
for a in trk:
    for p in pads:
        if a["lay"]!=p["lay"] or a["net"]==p["net"]: continue
        g=dsegrect(a,p)-a["r"]
        if g<6.0: V.append((round(g,2),"T-P",a["net"],p["tag"],a["id"][:8],""))
# 4 via-pad
for v in via:
    for p in pads:
        if v["net"]==p["net"]: continue
        g=drect(v["x"],v["y"],p)-v["r"]
        if g<6.0: V.append((round(g,2),"V-P",v["net"],p["tag"],v["id"][:8],""))
# 5 via-via
for i in range(len(via)):
    for j in range(i+1,len(via)):
        a,b=via[i],via[j]
        if a["net"]==b["net"]: continue
        g=math.hypot(a["x"]-b["x"],a["y"]-b["y"])-a["r"]-b["r"]
        if g<6.0: V.append((round(g,2),"V-V",a["net"],b["net"],a["id"][:8],b["id"][:8]))
# 6 pad-pad
for i in range(len(pads)):
    for j in range(i+1,len(pads)):
        a,b=pads[i],pads[j]
        if a["lay"]!=b["lay"] or a["net"]==b["net"]: continue
        g=math.hypot(a["x"]-b["x"],a["y"]-b["y"])-a["rx"]-b["rx"]-a["ry"]-b["ry"]
        if g<6.0: V.append((round(g,2),"P-P",a["tag"],b["tag"],"",""))
print("total violations <6mil:",len(V))
for v in sorted(V)[:40]: print(v)
