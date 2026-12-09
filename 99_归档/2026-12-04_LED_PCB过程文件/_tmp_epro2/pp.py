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
        via.append(dict(x=bd["centerX"],y=bd["centerY"],r=bd["viaDiameter"]/2.0,net=bd["netName"],id=hd["id"]))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]; pads.append(dict(x=p["x"],y=p["y"],rx=sh[1]/2.0,ry=sh[2]/2.0,rot=p["rot"],lay=p["layer"],net=p["net"],tag=c["des"]+"."+p["num"]))
for p in D["standalonePads"]:
    if p.get("metal"): pads.append(dict(x=p["x"],y=p["y"],rx=p["shape"][1]/2.0,ry=p["shape"][2]/2.0,rot=p["rot"],lay=p["layer"],net=p["net"],tag=p["num"]))
def corners(p):
    a=math.radians(p["rot"]); c,s=math.cos(a),math.sin(a); out=[]
    for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):
        lx,ly=sx*p["rx"],sy*p["ry"]
        out.append((p["x"]+lx*c-ly*s, p["y"]+lx*s+ly*c))
    return out
def sdist(p1,p2,p3,p4):
    def pt(p,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]; L2=dx*dx+dy*dy
        t=0 if L2==0 else max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L2))
        return math.hypot(p[0]-(a[0]+t*dx),p[1]-(a[1]+t*dy))
    best=1e9
    for k in range(11):
        t=k/10.0
        best=min(best,pt((p1[0]+(p2[0]-p1[0])*t,p1[1]+(p2[1]-p1[1])*t),p3,p4))
        best=min(best,pt((p3[0]+(p4[0]-p3[0])*t,p3[1]+(p4[1]-p3[1])*t),p1,p2))
    return best
def polydist(A,B):
    best=1e9
    for i in range(4):
        for j in range(4):
            best=min(best,sdist(A[i],A[(i+1)%4],B[j],B[(j+1)%4]))
    return best
def inside(pt,poly):
    c=False
    for i in range(4):
        a,b=poly[i],poly[(i+1)%4]
        if (a[1]>pt[1])!=(b[1]>pt[1]):
            xi=a[0]+(pt[1]-a[1])/(b[1]-a[1])*(b[0]-a[0])
            if pt[0]<xi: c=not c
    return c
V=[]
for i in range(len(pads)):
    for j in range(i+1,len(pads)):
        a,b=pads[i],pads[j]
        if a["lay"]!=b["lay"] or a["net"]==b["net"]: continue
        A,B=corners(a),corners(b)
        if inside(A[0],B) or inside(B[0],A): g=-1.0
        else: g=polydist(A,B)
        if g<6.0: V.append((round(g,2),"P-P",a["tag"],b["tag"]))
print("pad-pad <6:",len(V))
for v in sorted(V)[:20]: print(v)
