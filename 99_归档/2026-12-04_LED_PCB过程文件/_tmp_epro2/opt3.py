import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
vias=[];segs=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")=="VIA": vias.append((hd["id"],bd["centerX"],bd["centerY"],bd["netName"],bd["viaDiameter"]/2))
    if hd.get("type")=="LINE" and "netName" in bd: segs.append((hd["id"],bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]))
def d2seg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
MINE={"c7038d55511b08d3","9c1b24409cb612d4","483d95548ff13885","ff79cd2ee6b49ed5"}
def score(path,w=15):
    best=999; who=None
    for i in range(len(path)-1):
        ax,ay=path[i]; bx,by=path[i+1]
        for v in vias:
            if v[3]=="V_COM": continue
            d=d2seg(v[1],v[2],ax,ay,bx,by)-v[4]-w/2
            if d<best: best=d; who=("via",v[0],v[3],round(d,1))
        for s in segs:
            if s[1]=="V_COM" or s[2]!=2 or s[0] in MINE: continue
            for t in range(0,51):
                px=ax+(bx-ax)*t/50; py=ay+(by-ay)*t/50
                d=d2seg(px,py,s[3],s[4],s[5],s[6])-(s[7]+w)/2
                if d<best: best=d; who=("trk",s[0],s[1],round(d,1))
    return round(best,1),who
cands={
 "A 直斜线下穿":[(2400,1724.4),(2390,1780),(2283,1883)],
 "B 先下后斜":[(2400,1724.4),(2390,1830),(2290,1900)],
 "C 原路":[(2400,1724.4),(2390,1778.5),(2282.71,1882.9)],
}
for k,v in cands.items(): print(k, score(v))
