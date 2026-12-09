import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
vias=[];segs=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type") not in ("VIA","LINE"): continue
    bd=json.loads(b.rstrip("|\r\n "))
    if hd["type"]=="VIA": vias.append((bd["centerX"],bd["centerY"],bd["netName"],bd["viaDiameter"]/2.0))
    elif "netName" in bd: segs.append((bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]/2.0))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]; pads.append((p["x"],p["y"],p["net"],sh[1]/2.0,sh[2]/2.0,p["rot"],p["layer"]))
for p in D["standalonePads"]:
    if p.get("metal"): pads.append((p["x"],p["y"],p["net"],p["shape"][1]/2.0,p["shape"][2]/2.0,p["rot"],p["layer"]))
def segpt(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
def segseg(a,b,c,d):
    best=1e9
    for i in range(41):
        t=i/40.0; best=min(best,segpt(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,c[0],c[1],d[0],d[1]))
    for i in range(41):
        t=i/40.0; best=min(best,segpt(c[0]+(d[0]-c[0])*t,c[1]+(d[1]-c[1])*t,a[0],a[1],b[0],b[1]))
    return best
def rectdist(px,py,rx,ry,ang):
    a=math.radians(-ang); c,s=math.cos(a),math.sin(a)
    lx=px*c-py*s; ly=px*s+py*c
    return math.hypot(max(abs(lx)-rx,0),max(abs(ly)-ry,0))
def segrect(a,b,rx,ry,ang):
    best=1e9
    for i in range(41):
        t=i/40.0
        best=min(best,rectdist(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,rx,ry,ang))
    return best
NEW=[((2400,1724.4),(2400,1763.8),1),((2400,1763.8),(2354,1763.8),1),((2354,1763.8),(2326,1763.8),1),((2326,1763.8),(2326,1882.9),1),((2326,1882.9),(2282.71,1882.9),1)]
res=[]
for a,b,lay in NEW:
    for s in segs:
        if s[0]=="V_COM" or s[1]!=lay: continue
        g=segseg(a,b,(s[2],s[3]),(s[4],s[5]))-s[6]-7.5
        if g<8: res.append((round(g,2),"trk",s[0],(round(s[2],1),round(s[3],1),round(s[4],1),round(s[5],1))))
    for v in vias:
        if v[2]=="V_COM": continue
        g=segpt(v[0],v[1],a[0],a[1],b[0],b[1])-v[3]-7.5
        if g<8: res.append((round(g,2),"via",v[2],(round(v[0],1),round(v[1],1),round(v[3],2))))
    for p in pads:
        if p[2]=="V_COM": continue
        g=segrect(a,b,p[3],p[4],p[5])-7.5
        if g<8: res.append((round(g,2),"pad",p[2],(round(p[0],1),round(p[1],1),round(p[3],2),round(p[4],2),round(p[5],1))))
seen=set()
for r in sorted(res):
    k=(r[1],r[2],r[3])
    if k in seen: continue
    seen.add(k); print(r)
print("flagged",len(res))
