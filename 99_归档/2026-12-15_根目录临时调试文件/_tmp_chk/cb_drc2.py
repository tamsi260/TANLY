import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]; lines=G["lines"]; vias=G["vias"]
def rect_pts(q):
    cx,cy,a=q["x"],q["y"],q["ang"]; w,h=q["w"],q["h"]
    r=math.radians(a); c,s=math.cos(r),math.sin(r)
    return [(cx+dx*c-dy*s, cy+dx*s+dy*c) for dx,dy in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def seg_pt_dist(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-x1,py-y1)
    t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))
def _ccw(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def segs_intersect(a,b,c,d):
    d1=_ccw(a,b,c); d2=_ccw(a,b,d); d3=_ccw(c,d,a); d4=_ccw(c,d,b)
    return ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0))
def seg_seg_dist(a1,a2,b1,b2):
    if segs_intersect(a1,a2,b1,b2): return 0.0
    return min(seg_pt_dist(*a1,*b1,*b2),seg_pt_dist(*a2,*b1,*b2),seg_pt_dist(*b1,*a1,*a2),seg_pt_dist(*b2,*a1,*a2))
def poly_edges(pts): return [(pts[i],pts[(i+1)%len(pts)]) for i in range(len(pts))]
def pt_in_poly(p,pts):
    x,y=p; c=False
    for (x1,y1),(x2,y2) in poly_edges(pts):
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
def poly_poly_dist(P,Q):
    if pt_in_poly(P[0],Q) or pt_in_poly(Q[0],P): return 0.0
    return min(seg_seg_dist(a,b,c,d) for a,b in poly_edges(P) for c,d in poly_edges(Q))
def seg_poly_dist(a,b,P):
    if pt_in_poly(a,P) or pt_in_poly(b,P): return 0.0
    return min(seg_seg_dist(a,b,c,d) for c,d in poly_edges(P))
def dist_pt_poly(x,y,P):
    if pt_in_poly((x,y),P): return -(min(seg_pt_dist(x,y,*a,*b) for a,b in poly_edges(P))+0) # negative inside
    return min(seg_pt_dist(x,y,*a,*b) for a,b in poly_edges(P))
# build per-layer item lists
def build(layer):
    items=[]
    for q in pads:
        if q["layer"]==1 and layer==1: items.append(("pad",q["net"],q,rect_pts(q)))
        if q["layer"]==12: items.append(("padth",q["net"],q,rect_pts(q)))
    for l in lines:
        if l["layerId"]==layer: items.append(("line",l["netName"],l,None))
    for v in vias: items.append(("via",v["netName"],v,None))
    return items
def pair_clear(a,b):
    ta,na,oa,ga=a; tb,nb,ob,gb=b
    if ta in("pad","padth") and tb in("pad","padth"): return poly_poly_dist(ga,gb)
    if ta=="line" and tb=="line":
        return seg_seg_dist((oa["startX"],oa["startY"]),(oa["endX"],oa["endY"]),(ob["startX"],ob["startY"]),(ob["endX"],ob["endY"]))-(oa["width"]+ob["width"])/2
    if ta=="line" and tb in("pad","padth"):
        return seg_poly_dist((oa["startX"],oa["startY"]),(oa["endX"],oa["endY"]),gb)-oa["width"]/2
    if ta in("pad","padth") and tb=="line":
        return seg_poly_dist((ob["startX"],ob["startY"]),(ob["endX"],ob["endY"]),ga)-ob["width"]/2
    if ta=="via" and tb=="via":
        return math.hypot(oa["centerX"]-ob["centerX"],oa["centerY"]-ob["centerY"])-(oa["viaDiameter"]+ob["viaDiameter"])/2
    if ta=="via" and tb=="line":
        return seg_pt_dist(oa["centerX"],oa["centerY"],ob["startX"],ob["startY"],ob["endX"],ob["endY"])-oa["viaDiameter"]/2-ob["width"]/2
    if ta=="line" and tb=="via":
        return seg_pt_dist(ob["centerX"],ob["centerY"],oa["startX"],oa["startY"],oa["endX"],oa["endY"])-ob["viaDiameter"]/2-oa["width"]/2
    if ta in("pad","padth") and tb=="via":
        x,y=ob["centerX"],ob["centerY"]
        if pt_in_poly((x,y),ga): return -ob["viaDiameter"]/2
        return min(seg_pt_dist(x,y,*p,*q) for p,q in poly_edges(ga))-ob["viaDiameter"]/2
    if ta=="via" and tb in("pad","padth"):
        x,y=oa["centerX"],oa["centerY"]
        if pt_in_poly((x,y),gb): return -oa["viaDiameter"]/2
        return min(seg_pt_dist(x,y,*p,*q) for p,q in poly_edges(gb))-oa["viaDiameter"]/2
    return 1e9
for layer in (1,2):
    items=build(layer)
    viol=[]
    for i in range(len(items)):
        for j in range(i+1,len(items)):
            a=items[i]; b=items[j]
            if a[1]==b[1] and a[1]: continue
            d=pair_clear(a,b)
            if d<5.0: viol.append((d,a[0],a[1],b[0],b[1],a[2],b[2]))
    viol.sort(key=lambda x:x[0])
    print("layer",layer,"items",len(items),"viol<5:",len(viol))
    for v in viol[:25]:
        def pos(x): return (round(x.get("x",x.get("centerX",x.get("startX",0))),1), round(x.get("y",x.get("centerY",x.get("startY",0))),1))
        print(f"  {v[0]:5.2f} {v[1]}({v[2]})@{pos(v[5])} vs {v[3]}({v[4]})@{pos(v[6])}")
