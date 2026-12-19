import json,sys,math,itertools,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"]]; lines=G["lines"]; vias=G["vias"]
print("pads",len(pads),"lines",len(lines),"vias",len(vias))
print("pads layers:",collections.Counter(q["layer"] for q in pads))
print("lines layers/nets:",collections.Counter((l["layerId"]) for l in lines))
def rect_pts(q):
    cx,cy,a=q["x"],q["y"],q["ang"]; w,h=q["w"],q["h"]
    r=math.radians(a); c,s=math.cos(r),math.sin(r)
    out=[]
    for dx,dy in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)):
        out.append((cx+dx*c-dy*s, cy+dx*s+dy*c))
    return out
def seg_pt_dist(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-x1,py-y1)
    t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))
def seg_seg_dist(a1,a2,b1,b2):
    if segs_intersect(a1,a2,b1,b2): return 0.0
    return min(seg_pt_dist(*a1,*b1,*b2),seg_pt_dist(*a2,*b1,*b2),seg_pt_dist(*b1,*a1,*a2),seg_pt_dist(*b2,*a1,*a2))
def _ccw(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def segs_intersect(a,b,c,d):
    d1=_ccw(a,b,c); d2=_ccw(a,b,d); d3=_ccw(c,d,a); d4=_ccw(c,d,b)
    return ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0))
def poly_edges(pts):
    return [(pts[i],pts[(i+1)%len(pts)]) for i in range(len(pts))]
def pt_in_poly(p,pts):
    x,y=p; c=False
    for (x1,y1),(x2,y2) in poly_edges(pts):
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
def poly_poly_dist(P,Q):
    if pt_in_poly(P[0],Q) or pt_in_poly(Q[0],P): return 0.0
    best=1e9
    for a,b in poly_edges(P):
        for c,d in poly_edges(Q):
            best=min(best,seg_seg_dist(a,b,c,d))
    return best
def seg_poly_dist(a,b,P):
    if pt_in_poly(a,P) or pt_in_poly(b,P): return 0.0
    best=1e9
    for c,d in poly_edges(P):
        best=min(best,seg_seg_dist(a,b,c,d))
    return best
# element list: (net, layer(s), type, geom)
# For clearance consider top layer elements (pads layer1, lines layer1, vias through); bottom lines layer2 too.
P1=[q for q in pads if q["layer"] in (1,0)]
L1=[l for l in lines if l["layerId"]==1]
L2=[l for l in lines if l["layerId"]==2]
print("P1",len(P1),"L1",len(L1),"L2",len(L2))
V=vias
def netkey(n): return n if n else "(none)"
items=[]
for q in P1: items.append(("pad",q["net"],rect_pts(q),q))
for l in L1: items.append(("line",l["netName"],[(l["startX"],l["startY"]),(l["endX"],l["endY"])],l))
for v in V: items.append(("via",v["netName"],[(v["centerX"],v["centerY"])],v))
def clearance(it1,it2):
    t1,n1,g1,o1=it1; t2,n2,g2,o2=it2
    if t1=="pad" and t2=="pad": return poly_poly_dist(g1,g2)
    if t1=="line" and t2=="line":
        d=seg_seg_dist(g1[0],g1[1],g2[0],g2[1]); return d-(o1["width"]+o2["width"])/2
    if t1=="line" and t2=="pad": return seg_poly_dist(g1[0],g1[1],g2)-o1["width"]/2
    if t1=="pad" and t2=="line": return seg_poly_dist(g2[0],g2[1],g1)-o2["width"]/2
    if t1=="via" and t2=="via": return math.hypot(g1[0][0]-g2[0][0],g1[0][1]-g2[0][1])-(o1["viaDiameter"]+o2["viaDiameter"])/2
    if t1=="via" and t2=="line": return seg_pt_dist(*g1[0],*g2[0],*g2[1])-o1["viaDiameter"]/2-o2["width"]/2
    if t1=="line" and t2=="via": return seg_pt_dist(*g2[0],*g1[0],*g1[1])-o2["viaDiameter"]/2-o1["width"]/2
    if t1=="via" and t2=="pad": return seg_pt_dist(*g1[0],*g2[0],*g2[1])-o1["viaDiameter"]/2  # placeholder
    if t1=="pad" and t2=="via":
        P=g1; x,y=g2[0]
        if pt_in_poly((x,y),P): return -o2["viaDiameter"]/2
        d=min(seg_pt_dist(x,y,*a,*b) for a,b in poly_edges(P)); return d-o2["viaDiameter"]/2
    return 1e9
# fix via-pad distance
viol=[]
n=len(items)
# spatial bucket speed: skip if far
for i in range(n):
    for j in range(i+1,n):
        t1,n1,g1,o1=items[i]; t2,n2,g2,o2=items[j]
        if n1==n2 and n1: continue
        if t1=="via" and t2=="pad":
            x,y=g2[0][0],g2[0][1]
            if pt_in_poly((x,y),g1): d=-o1["viaDiameter"]/2
            else: d=min(seg_pt_dist(x,y,*a,*b) for a,b in poly_edges(g1))-o1["viaDiameter"]/2
        elif t1=="pad" and t2=="via":
            x,y=g1[0][0],g1[0][1]
            if pt_in_poly((x,y),g2): d=-o2["viaDiameter"]/2
            else: d=min(seg_pt_dist(x,y,*a,*b) for a,b in poly_edges(g2))-o2["viaDiameter"]/2
        else:
            d=clearance(items[i],items[j])
        if d<5.0:
            viol.append((d,t1,n1,t2,n2,g1,g2))
viol.sort(key=lambda x:x[0])
print("violations <5mil:",len(viol))
for v in viol[:30]:
    print(f"  {v[0]:5.2f}  {v[1]}({v[2]})  {v[3]}({v[4]})")
