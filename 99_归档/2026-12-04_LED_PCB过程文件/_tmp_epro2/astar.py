import json,sys,math,heapq
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
trk2=[];vias=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    t=hd.get("type")
    if t=="LINE" and bd.get("layerId")==2 and bd.get("netName")!="V_COM":
        trk2.append((bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]/2.0,bd["netName"]))
    if t=="VIA":
        vias.append((bd["centerX"],bd["centerY"],bd["viaDiameter"]/2.0,bd["netName"]))
S=(2400.0,1724.4); G=(2282.71,1882.9)
MARGIN=6.0; HW=15/2.0
def dseg(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))
def blocked(x,y):
    for t in trk2:
        if dseg(x,y,t[0],t[1],t[2],t[3]) < t[4]+HW+MARGIN: return True
    for v in vias:
        if v[3]=="V_COM": continue
        if math.hypot(x-v[0],y-v[1]) < v[2]+HW+MARGIN: return True
    return False
step=2.0
x0,x1,y0,y1=2270,2450,1690,1920
nx=int((x1-x0)/step)+1; ny=int((y1-y0)/step)+1
def tocell(x,y): return (int(round((x-x0)/step)),int(round((y-y0)/step)))
def toxy(c): return (x0+c[0]*step, y0+c[1]*step)
start=tocell(*S); goal=tocell(*G)
import collections
dist={start:0.0}; prev={}; pq=[(0.0,start)]; seen=set()
while pq:
    d,c=heapq.heappop(pq)
    if c in seen: continue
    seen.add(c)
    if c==goal: break
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        n=(c[0]+dx,c[1]+dy)
        if n[0]<0 or n[1]<0 or n[0]>=nx or n[1]>=ny: continue
        px,py=toxy(n)
        if n!=goal and n!=start and blocked(px,py): continue
        nd=d+math.hypot(dx,dy)*step
        if nd<dist.get(n,1e9):
            dist[n]=nd; prev[n]=c; heapq.heappush(pq,(nd+math.hypot(toxy(goal)[0]-px,toxy(goal)[1]-py),n))
if goal not in dist: print("NO PATH"); sys.exit()
path=[goal]; c=goal
while c!=start: c=prev[c]; path.append(c)
path.reverse()
pts=[ (round(toxy(c)[0],1),round(toxy(c)[1],1)) for c in path]
# 简化折线
simp=[pts[0]]
i=0
while i<len(pts)-1:
    j=len(pts)-1
    while j>i+1:
        ok=True
        for k in range(1,60):
            t=k/60.0
            px=pts[i][0]+(pts[j][0]-pts[i][0])*t; py=pts[i][1]+(pts[j][1]-pts[i][1])*t
            if blocked(px,py): ok=False; break
        if ok: break
        j-=1
    simp.append(pts[j]); i=j
print("len",len(simp)); print(json.dumps(simp))
