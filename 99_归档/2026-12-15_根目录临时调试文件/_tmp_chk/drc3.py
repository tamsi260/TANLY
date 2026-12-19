import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\lb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]
lines=G["lines"]; vias=G["vias"]
def segseg(a,b,c,d):
    def ps(p,a,b):
        ax,ay=a; bx,by=b; px,py=p
        dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
        t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L)) if L>0 else 0
        return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
    def inter(a,b,c,d):
        def cr(o,p,q): return (p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0])
        d1,d2,d3,d4=cr(c,d,a),cr(c,d,b),cr(a,b,c),cr(a,b,d)
        return (d1*d2<0) and (d3*d4<0)
    if inter(a,b,c,d): return 0.0
    return min(ps(a,c,d),ps(b,c,d),ps(c,a,b),ps(d,a,b))
def pt_rect(px,py,q):
    # rect centered q.x,q.y rotated q.ang (w along x, h along y)
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=px-q["x"],py-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return math.hypot(max(abs(lx)-q["w"]/2,0),max(abs(ly)-q["h"]/2,0))
def seg_pad(l,q):
    x1,y1,x2,y2=l["startX"],l["startY"],l["endX"],l["endY"]
    n=max(2,int(math.hypot(x2-x1,y2-y1)/1.0)+2)
    return min(pt_rect(x1+(x2-x1)*i/(n-1),y1+(y2-y1)*i/(n-1),q) for i in range(n))
def seg_via(l,v):
    r=math.hypot(v["centerX"]-v["centerY"]*0,0)
    return max(0.0, segseg((l["startX"],l["startY"]),(l["endX"],l["endY"]),(v["centerX"],v["centerY"]),(v["centerX"],v["centerY"]))-v["viaDiameter"]/2)
def pad_via(q,v):
    return max(0.0,pt_rect(v["centerX"],v["centerY"],q)-v["viaDiameter"]/2)
viol=[]
# track-track same layer diff net
for i in range(len(lines)):
    a=lines[i]
    for j in range(i+1,len(lines)):
        b=lines[j]
        if a["layerId"]!=b["layerId"] or a["netName"]==b["netName"]: continue
        d=segseg((a["startX"],a["startY"]),(a["endX"],a["endY"]),(b["startX"],b["startY"]),(b["endX"],b["endY"]))-a["width"]/2-b["width"]/2
        if d<6: viol.append((d,"trk-trk",a["netName"],b["netName"],a["layerId"],(round(a["startX"],1),round(a["startY"],1)),(round(b["startX"],1),round(b["startY"],1))))
# pad-pad / track-pad / via-pad same layer
for q in pads:
    for l in lines:
        if l["layerId"]!=q["layer"] or l["netName"]==q["net"]: continue
        d=seg_pad(l,q)-l["width"]/2
        if d<6: viol.append((d,"trk-pad",l["netName"],q["net"],q["layer"],(round(l["startX"],1),round(l["startY"],1)),(q["name"][:16],q["num"])))
    for v in vias:
        if v["netName"]==q["net"]: continue
        d=pad_via(q,v)
        if d<6: viol.append((d,"via-pad",v["netName"],q["net"],q["layer"],(round(v["centerX"],1),round(v["centerY"],1)),(q["name"][:16],q["num"])))
for i in range(len(pads)):
    for j in range(i+1,len(pads)):
        q1,q2=pads[i],pads[j]
        if q1["layer"]!=q2["layer"] or q1["net"]==q2["net"]: continue
        # sample perimeter of q1
        r=math.radians(q1["ang"]); c,s=math.cos(r),math.sin(r)
        pts=[]
        W,H=q1["w"],q1["h"]
        for t in range(0, int((2*(W+H))/2)+1):
            tt=(t*2)%(2*(W+H))
            if tt<W: lx,ly=-W/2+tt,-H/2
            elif tt<W+H: lx,ly=W/2,-H/2+(tt-W)
            elif tt<2*W+H: lx,ly=W/2-(tt-W-H),H/2
            else: lx,ly=-W/2,H/2-(tt-2*W-H)
            pts.append((q1["x"]+lx*c-ly*s, q1["y"]+lx*s+ly*c))
        d=min(pt_rect(px,py,q2) for px,py in pts)
        if d<6: viol.append((d,"pad-pad",q1["net"],q2["net"],q1["layer"],(q1["name"][:16],q1["num"]),(q2["name"][:16],q2["num"])))
# track-via diff net (same net any layer no)
for l in lines:
    for v in vias:
        if l["netName"]==v["netName"]: continue
        d=seg_via(l,v)-l["width"]/2
        if d<6: viol.append((d,"trk-via",l["netName"],v["netName"],l["layerId"],(round(l["startX"],1),round(l["startY"],1)),(round(v["centerX"],1),round(v["centerY"],1))))
viol.sort(key=lambda x:x[0])
print("violations <6mil:",len(viol))
for v in viol[:80]: print("  ",round(v[0],2),v[1:])
print("--- via size stats")
import collections
print(collections.Counter((v["viaDiameter"],v["holeDiameter"]) for v in vias))
print("--- board r 885.83; edge check (copper to edge < 20 mil)")
edges=[]
for l in lines:
    for x,y in ((l["startX"],l["startY"]),(l["endX"],l["endY"])):
        r=math.hypot(x-2000,y-2000); 
        if 885.83-r<25: edges.append(("trk",l["netName"],l["layerId"],round(r,1)))
for v in vias:
    r=math.hypot(v["centerX"]-2000,v["centerY"]-2000)
    if 885.83-r<25: edges.append(("via",v["netName"],round(r,1)))
for q in pads:
    # outer corner approx
    r=math.hypot(q["x"]-2000,q["y"]-2000)
    if r>850: edges.append(("pad",q["name"][:14],q["num"],round(r,1)))
print("edge-near:",len(edges)); print(edges[:30])
