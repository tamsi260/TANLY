import json, math, itertools, collections, sys
import numpy as np

MM = 39.3700787  # mil per mm
import sys
D = json.load(open(sys.argv[1] if len(sys.argv)>1 else r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
CX, CY, RAD = D["outline"]["cx"], D["outline"]["cy"], D["outline"]["r"]

def rot_pt(x, y, deg, cx, cy):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    dx, dy = x - cx, y - cy
    return (cx + dx*c - dy*s, cy + dx*s + dy*c)

class Obj:
    __slots__ = ("kind","net","layers","name","geom","radius","bbox")
    def __init__(self, kind, net, layers, name, geom, radius=0.0):
        self.kind, self.net, self.layers, self.name = kind, net, layers, name
        self.geom, self.radius = geom, radius
        self.bbox = self._bbox()
    def _bbox(self):
        g = self.geom
        if self.kind in ("track",):
            (x1,y1),(x2,y2) = g
            r = self.radius
            return (min(x1,x2)-r, min(y1,y2)-r, max(x1,x2)+r, max(y1,y2)+r)
        if self.kind in ("rect",):
            (cxx,cyy),(w,h),rot = g
            pts = rect_pts(cxx,cyy,w,h,rot)
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            r=self.radius
            return (min(xs)-r,min(ys)-r,max(xs)+r,max(ys)+r)
        if self.kind == "circle":
            (cxx,cyy),r0 = g
            r = r0 + self.radius
            return (cxx-r, cyy-r, cxx+r, cyy+r)
        return (0,0,0,0)

def rect_pts(cx, cy, w, h, rot):
    hw, hh = w/2.0, h/2.0
    base = [(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]
    return [rot_pt(cx+px, cy+py, rot, cx, cy) for px,py in base]

def seg_seg(p1,p2,q1,q2):
    # min distance between two segments
    def pt_seg(p,a,b):
        ax,ay=a; bx,by=b; px,py=p
        dx,dy=bx-ax,by-ay
        L2=dx*dx+dy*dy
        if L2==0: return math.hypot(px-ax,py-ay)
        t=max(0.0,min(1.0,((px-ax)*dx+(py-ay)*dy)/L2))
        return math.hypot(px-(ax+t*dx), py-(ay+t*dy))
    # check intersection
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    d1=cross(q1,q2,p1); d2=cross(q1,q2,p2); d3=cross(p1,p2,q1); d4=cross(p1,p2,q2)
    if ((d1>0 and d2<0) or (d1<0 and d2>0)) and ((d3>0 and d4<0) or (d3<0 and d4>0)):
        return 0.0
    return min(pt_seg(p1,q1,q2), pt_seg(p2,q1,q2), pt_seg(q1,p1,p2), pt_seg(q2,p1,p2))

def pt_in_rect(p, cx, cy, w, h, rot):
    a=math.radians(-rot); c,s=math.cos(a),math.sin(a)
    dx,dy=p[0]-cx,p[1]-cy
    lx,ly=dx*c-dy*s, dx*s+dy*c
    return abs(lx)<=w/2 and abs(ly)<=h/2

def obj_dist(a,b):
    if a.kind=="track" and b.kind=="track":
        return seg_seg(a.geom[0],a.geom[1],b.geom[0],b.geom[1]) - a.radius - b.radius
    if a.kind=="track" and b.kind=="circle":
        return seg_seg(a.geom[0],a.geom[1],b.geom[0],b.geom[0]) - a.radius - b.radius
    if a.kind=="circle" and b.kind=="track":
        return obj_dist(b,a)
    if a.kind=="circle" and b.kind=="circle":
        return math.hypot(a.geom[0][0]-b.geom[0][0], a.geom[0][1]-b.geom[0][1]) - a.radius - b.radius
    if a.kind=="track" and b.kind=="rect":
        (cxx,cyy),(w,h),rot = b.geom
        if pt_in_rect(a.geom[0],cxx,cyy,w,h,rot) or pt_in_rect(a.geom[1],cxx,cyy,w,h,rot):
            return -a.radius
        pts = rect_pts(cxx,cyy,w,h,rot)
        d = min(seg_seg(a.geom[0],a.geom[1],pts[i],pts[(i+1)%4]) for i in range(4))
        return d - a.radius
    if a.kind=="rect" and b.kind=="track":
        return obj_dist(b,a)
    if a.kind=="circle" and b.kind=="rect":
        (cxx,cyy),(w,h),rot=b.geom
        if pt_in_rect(a.geom[0],cxx,cyy,w,h,rot): return -a.radius
        pts=rect_pts(cxx,cyy,w,h,rot)
        d=min(seg_seg(a.geom[0],a.geom[0],pts[i],pts[(i+1)%4]) for i in range(4))
        return d-a.radius
    if a.kind=="rect" and b.kind=="circle":
        return obj_dist(b,a)
    if a.kind=="rect" and b.kind=="rect":
        (c1,w1,r1),(c2,w2,r2) = a.geom,b.geom
        if pt_in_rect(c1,c2[0],c2[1],w2[0],w2[1],r2) or pt_in_rect(c2,c1[0],c1[1],w1[0],w1[1],r1):
            return 0.0
        p1=rect_pts(c1[0],c1[1],w1[0],w1[1],r1); p2=rect_pts(c2[0],c2[1],w2[0],w2[1],r2)
        return min(seg_seg(p1[i],p1[(i+1)%4],p2[j],p2[(j+1)%4]) for i in range(4) for j in range(4))
    raise ValueError((a.kind,b.kind))

def build(rotmode=1):
    objs=[]
    for l in D["lines"]:
        objs.append(Obj("track", l["net"], {l["layer"]}, f"track:{l['id'][:6]}",
                        ((l["x1"],l["y1"]),(l["x2"],l["y2"])), l["w"]/2.0))
    for i,v in enumerate(D["vias"]):
        objs.append(Obj("circle", v["net"], {1,2}, f"via{i+1}", ((v["x"],v["y"]), v["pad"]/2.0)))
    for c in D["comps"]:
        for p in c["pins"]:
            sh=p["shape"]; kind=sh[0]
            if kind in ("RECT","ROUNDRECT"):
                w,h=sh[1],sh[2]; rot=p["rot"]*rotmode
                objs.append(Obj("rect", p["net"], {p["layer"]}, f"{c['des']}.{p['num']}",
                                ((p["x"],p["y"]),(w,h),rot)))
            elif kind in ("ELLIPSE","OVAL","CIRCLE"):
                w,h=sh[1],sh[2]
                objs.append(Obj("circle", p["net"], {p["layer"]}, f"{c['des']}.{p['num']}",
                                ((p["x"],p["y"]),(max(w,h)/2.0))))
            else:
                print("UNKNOWN PAD SHAPE", kind, c["des"], p["num"], sh)
    for p in D["standalonePads"]:
        sh=p["shape"]
        objs.append(Obj("circle", "", {p["layer"]}, f"{p['num']}", ((p["x"],p["y"]), sh[1]/2.0)))
    return objs

# ---- rotation sanity: LED pad1 vs pad2 gap
for mode in (1,-1):
    objs=build(mode)
    by={o.name:o for o in objs}
    gaps=[]
    for i in range(1,17):
        a=by[f"D{i}.1"]; b=by[f"D{i}.2"]
        gaps.append(obj_dist(a,b))
    print(f"rotmode={mode} pad1-pad2 gaps: min={min(gaps):.2f} max={max(gaps):.2f}")

objs=build(1)
by={o.name:o for o in objs}

# ---- 1. clearance by layer
def check_clearance(objs, thr=7.87):
    buckets=collections.defaultdict(list)
    for o in objs:
        for ly in o.layers:
            buckets[ly].append(o)
    out=[]
    for ly, arr in buckets.items():
        n=len(arr)
        for i in range(n):
            a=arr[i]
            for j in range(i+1,n):
                b=arr[j]
                if a.net==b.net and a.net!="": continue
                if a.kind=="circle" and b.kind=="circle" and a.name.startswith("MH"): continue
                if a.bbox[2]+thr < b.bbox[0] or b.bbox[2]+thr < a.bbox[0]: continue
                if a.bbox[3]+thr < b.bbox[1] or b.bbox[3]+thr < a.bbox[1]: continue
                d=obj_dist(a,b)
                if d<thr:
                    out.append((round(d,2), ly, a.name, a.net, b.name, b.net))
    out.sort()
    return out

cl=check_clearance(objs)
print("\n== clearance < 7.87mil (0.2mm), layer-specific ==")
print("count:", len(cl))
for row in cl[:40]: print(row)

# ---- 2. copper to board edge
print("\n== copper to board edge ==")
edge=[]
for o in objs:
    if o.net=="" and o.name.startswith("MH"): continue
    # farthest copper point from board centre
    if o.kind=="track":
        d=max(math.hypot(p[0]-CX,p[1]-CY) for p in o.geom)+o.radius
    elif o.kind=="circle":
        d=math.hypot(o.geom[0][0]-CX,o.geom[0][1]-CY)+o.radius
    else:
        d=max(math.hypot(p[0]-CX,p[1]-CY) for p in rect_pts(o.geom[0][0],o.geom[0][1],o.geom[1][0],o.geom[1][1],o.geom[2]))+o.radius
    edge.append((round(RAD-d,2), o.name, o.net, o.kind))
edge.sort()
for e in edge[:15]: print(e, "outside!" if e[0]<0 else "")

# ---- 3. via in pad
print("\n== via in pad ==")
pads=[o for o in objs if o.kind=="rect" and "." in o.name]
vias=[o for o in objs if o.kind=="circle" and o.name.startswith("via")]
vip=[]
for v in vias:
    for p in pads:
        (cxx,cyy),(w,h),r=p.geom
        if pt_in_rect(v.geom[0],cxx,cyy,w,h,r):
            vip.append((v.name,p.name,p.net)); break
print("via-in-pad count:", len(vip))
print(collections.Counter(p for _,p,_ in vip))

# ---- 4. stats
print("\n== object stats ==")
print("tracks:", sum(1 for o in objs if o.kind=="track"), "vias:", len(vias), "pads:", len(pads))
print("via dims:", collections.Counter((v.geom[1]*2, ) for v in vias))
