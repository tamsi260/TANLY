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
CAND=[]
for xv in [2250,2260,2270,2280,2290,2300,2310,2318,2325]:
    path=[(2400,1724.4),(xv,1724.4),(xv,1955),(2303.98,1964.93)]
    def score(seg=path,w=15):
        best=999; who=None
        for i in range(len(seg)-1):
            ax,ay=seg[i]; bx,by=seg[i+1]
            for v in vias:
                if v[3]=="V_COM": continue
                d=d2seg(v[1],v[2],ax,ay,bx,by)-v[4]-w/2
                if d<best: best=d; who=("via",v[0],v[3])
            for s in segs:
                if s[1]=="V_COM" or s[2]!=2: continue
                if any(abs(s[3]-p[0])<0.01 and abs(s[4]-p[1])<0.01 for p in seg): continue
                # 线段-线段最近距离（采样近似）
                for t in range(0,101):
                    px=ax+(bx-ax)*t/100; py=ay+(by-ay)*t/100
                    d=d2seg(px,py,s[3],s[4],s[5],s[6])-(s[7]+w)/2
                    if d<best: best=d; who=("trk",s[0],s[1])
        return best,who
    b,w=score(); CAND.append((round(b,1),xv,w))
for c in sorted(CAND,reverse=True): print(c)
