import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]; lines=G["lines"]; vias=G["vias"]
def seg_dist(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-x1,py-y1)
    t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))
def pad_dist(px,py,q):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=px-q["x"],py-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return math.hypot(max(0,abs(lx)-q["w"]/2),max(0,abs(ly)-q["h"]/2))
targets=[("A U5.12-11 bridge",2877.2,2770.2,(2864.4,2770.2,2890.0,2770.2)),
         ("B U5.12 up",2857.2,2815.0,(2857.2,2872.8,2857.2,2778.7)),
         ("C U4.12 horiz",2450.0,2130.0,(2599.1,2130.0,2370.0,2130.0)),
         ("D RPD4.1 up",2600.6,2100.0,(2600.6,2130.0,2600.6,2050.0))]
for name,x,y,excl in targets:
    best=(1e9,None)
    for l in lines:
        if l["layerId"]!=1: continue
        if abs(l["startX"]-excl[0])<0.2 and abs(l["startY"]-excl[1])<0.2 and abs(l["endX"]-excl[2])<0.2 and abs(l["endY"]-excl[3])<0.2: continue
        d=seg_dist(x,y,l["startX"],l["startY"],l["endX"],l["endY"])-l["width"]/2
        if d<best[0]: best=(d,("line",l["netName"],round(l['startX'],1),round(l['startY'],1),round(l['endX'],1),round(l['endY'],1),l["width"]))
    for q in pads:
        if q["layer"]!=1: continue
        d=pad_dist(x,y,q)
        if d<best[0]: best=(d,("pad",q["des"],q["num"],q["net"]))
    for v in vias:
        d=math.hypot(x-v["centerX"],y-v["centerY"])-v["viaDiameter"]/2
        if d<best[0]: best=(d,("via",v["netName"],round(v['centerX'],1),round(v['centerY'],1),v["viaDiameter"]))
    print(f"{name} ({x},{y}): nearest OTHER copper {best[0]:.1f} mil -> {best[1]}")
