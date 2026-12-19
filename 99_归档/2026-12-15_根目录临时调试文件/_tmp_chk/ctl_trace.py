import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]
lines=G["lines"]; vias=G["vias"]
def near(p,q,t): return math.hypot(p[0]-q[0],p[1]-q[1])<=t
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
def in_pad(x,y,q,tol=1.5):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=x-q["x"],y-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return abs(lx)<=q["w"]/2+tol and abs(ly)<=q["h"]/2+tol
# for a given pad: BFS over top-layer GND lines connected via endpoints, report reached pads/vias/lines count and nearest via
for des,num in (("U4","12"),("RPD4","1"),("RPD4","2"),("U5","12")):
    q=[x for x in pads if x["des"]==des and x["num"]==num][0]
    seen=set(); frontier=[0]; lines_seen=[]
    # start lines touching pad
    cur=[l for l in lines if l["netName"]=="GND" and l["layerId"]==1 and (in_pad(l["startX"],l["startY"],q,2) or in_pad(l["endX"],l["endY"],q,2))]
    seen_lines=set(id(l) for l in cur)
    via_hit=[]; pad_hit=[]
    changed=True
    while changed:
        changed=False
        for l in list(lines):
            if l["netName"]!="GND" or l["layerId"]!=1 or id(l) in seen_lines: continue
            pts=[(l["startX"],l["startY"]),(l["endX"],l["endY"])]
            for l2 in [x for x in lines if x["netName"]=="GND" and x["layerId"]==1 and id(x) in seen_lines]:
                pts2=[(l2["startX"],l2["startY"]),(l2["endX"],l2["endY"])]
                if any(near(a,b,1.0) for a in pts for b in pts2):
                    seen_lines.add(id(l)); changed=True; break
            if id(l) in seen_lines: continue
            for v in vias:
                if v["netName"]=="GND" and (near((v["centerX"],v["centerY"]),pts[0],1.0) or near((v["centerX"],v["centerY"]),pts[1],1.0) or near((v["centerX"],v["centerY"]),pts[0],v["viaDiameter"]/2) or near((v["centerX"],v["centerY"]),pts[1],v["viaDiameter"]/2)):
                    pass
        # vias reached by any seen line endpoint
        via_hit=[]
        for l in lines:
            if id(l) in seen_lines:
                for p in ((l["startX"],l["startY"]),(l["endX"],l["endY"])):
                    for v in vias:
                        if v["netName"]=="GND" and near(p,(v["centerX"],v["centerY"]),max(v["viaDiameter"]/2,3)):
                            via_hit.append((round(v["centerX"],1),round(v["centerY"],1),v["viaDiameter"]))
        pad_hit=[(x["des"],x["num"],round(x["x"],1),round(x["y"],1)) for x in pads if x["net"]=="GND" and x["layer"]==1 and x is not q and any(in_pad(x["x"],x["y"],x)==False for _ in [0]) and any(in_pad(x["x"],x["y"],x) for _ in [0])]
    print("==",des,num,"lines",len(seen_lines),"vias",sorted(set(via_hit))[:8])
    # report other pads touched by seen lines
    touched=set()
    for l in lines:
        if id(l) in seen_lines:
            for p in ((l["startX"],l["startY"]),(l["endX"],l["endY"])):
                for x in pads:
                    if x["net"]=="GND" and in_pad(p[0],p[1],x,2): touched.add((x["des"],x["num"]))
    print("   touches GND pads:",sorted(touched))
