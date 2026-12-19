import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\lb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]
lines=G["lines"]; vias=G["vias"]
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
def in_pad(x,y,q):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=x-q["x"],y-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return abs(lx)<=q["w"]/2+0.8 and abs(ly)<=q["h"]/2+0.8
def on_seg(x,y,l,tol=0.8):
    ax,ay,bx,by=l["startX"],l["startY"],l["endX"],l["endY"]
    dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
    t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L)) if L>0 else 0
    return math.hypot(x-(ax+t*dx),y-(ay+t*dy))<=tol
nets=sorted({q["net"] for q in pads}|{l["netName"] for l in lines}|{v["netName"] for v in vias})
for net in nets:
    if not net: continue
    P=[q for q in pads if q["net"]==net]; L=[l for l in lines if l["netName"]==net]; V=[v for v in vias if v["netName"]==net]
    # union-find
    items=[("p",i) for i in range(len(P))]+[("l",i) for i in range(len(L))]+[("v",i) for i in range(len(V))]
    par=list(range(len(items)))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    def u(a,b):
        a,b=f(a),f(b)
        if a!=b: par[a]=b
    # track endpoints to pads/vias/tracks (same layer)
    for i,l in enumerate(L):
        for x,y in ((l["startX"],l["startY"]),(l["endX"],l["endY"])):
            for j,q in enumerate(P):
                if q["layer"]==l["layerId"] and in_pad(x,y,q): u(len(P)+i,len(P)+len(L)+0) if False else u(len(P)+i,j)
            for k,v in enumerate(V):
                if math.hypot(x-v["centerX"],y-v["centerY"])<=v["viaDiameter"]/2+0.5: u(len(P)+i,len(P)+len(L)+k)
            for j2,l2 in enumerate(L):
                if j2!=i and l2["layerId"]==l["layerId"] and on_seg(x,y,l2): u(len(P)+i,len(P)+j2)
        for k,v in enumerate(V):
            if on_seg(v["centerX"],v["centerY"],l,0.5): u(len(P)+i,len(P)+len(L)+k)
    for k,v in enumerate(V):
        for j,q in enumerate(P):
            if in_pad(v["centerX"],v["centerY"],q): u(len(P)+len(L)+k,j)
    roots=collections.Counter(f(i) for i in range(len(items)))
    print(f"{net:10s} pads={len(P):2d} lines={len(L):3d} vias={len(V):2d} islands={len(roots)}")
