import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
vias=[];segs=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")=="VIA": vias.append((hd["id"],bd["centerX"],bd["centerY"],bd["netName"],bd["viaDiameter"],bd["holeDiameter"]))
    if hd.get("type")=="LINE" and "netName" in bd: segs.append((hd["id"],bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]))
def d2seg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
print("--- vias near my new V_COM path")
for s in segs:
    if s[1]!="V_COM" or s[2]!=2: continue
    if (s[3],s[4]) not in [(2400,1724.4),(2340,1724.4),(2330,1960),(2303.98,1964.93)]: continue
    print("SEG",s[0],s[3:7])
    for v in vias:
        d=d2seg(v[1],v[2],s[3],s[4],s[5],s[6])
        if d<15 and v[3]!="V_COM": print(f"   {d:5.1f} mil -> {v[0]} {v[3]} ({v[1]},{v[2]}) od={v[4]}")
print("--- via near (2361.77,1722.4)?")
for v in vias:
    if abs(v[1]-2361.77)<2 and abs(v[2]-1722.4)<2: print("   ",v)
