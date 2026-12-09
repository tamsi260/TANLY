import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
def rpts(cx,cy,w,h,rot):
    a=math.radians(rot);c,s=math.cos(a),math.sin(a)
    out=[]
    for px,py in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]:
        out.append((cx+px*c-py*s, cy+px*s+py*c))
    return out
def seg_pt(p,a,b):
    (px,py),(ax,ay),(bx,by)=p,a,b
    dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L))
    return (ax+t*dx, ay+t*dy)
def d_pt_seg(p,a,b):
    q=seg_pt(p,a,b); return math.hypot(p[0]-q[0],p[1]-q[1])
def seg_seg(a,b,c,d):
    def cross(o,p,q): return (p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0])
    d1,d2=cross(c,d,a),cross(c,d,b); d3,d4=cross(a,b,c),cross(a,b,d)
    if ((d1>0)!=(d2>0)) and ((d3>0)!=(d4>0)): return 0.0
    return min(d_pt_seg(a,c,d),d_pt_seg(b,c,d),d_pt_seg(c,a,b),d_pt_seg(d,a,b))
def seg_poly(a,b,poly):
    n=len(poly); best=1e9
    for i in range(n):
        best=min(best,seg_seg(a,b,poly[i],poly[(i+1)%n]))
    return best
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        if p["layer"]!=1: continue
        w,h=p["shape"][1],p["shape"][2]
        poly=rpts(p["x"],p["y"],w,h,p["rot"])
        pads.append((c["des"],p,poly))
out=[]
for l in D["lines"]:
    if l["layer"]!=1: continue
    a,b=(l["x1"],l["y1"]),(l["x2"],l["y2"])
    hw=l["w"]/2
    for des,p,poly in pads:
        if p["net"]==l["net"]: continue
        g=seg_poly(a,b,poly)-hw
        if g<7.87:
            out.append((round(g,2),l["id"],l["net"],a,b,l["w"],des,p["num"],p["net"],p["x"],p["y"]))
out.sort()
for o in out: print(o)
print("count",len(out))
