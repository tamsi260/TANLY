import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]; lines=G["lines"]; vias=G["vias"]
def near(p,q,t): return math.hypot(p[0]-q[0],p[1]-q[1])<=t
def in_pad(x,y,q,tol=1.5):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=x-q["x"],y-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return abs(lx)<=q["w"]/2+tol and abs(ly)<=q["h"]/2+tol
def island(des,num):
    q=[x for x in pads if x["des"]==des and x["num"]==num][0]
    cur=[l for l in lines if l["netName"]=="GND" and l["layerId"]==1 and (in_pad(l["startX"],l["startY"],q,2) or in_pad(l["endX"],l["endY"],q,2))]
    seen=set(id(l) for l in cur)
    ch=True
    while ch:
        ch=False
        for l in lines:
            if l["netName"]!="GND" or l["layerId"]!=1 or id(l) in seen: continue
            pts=[(l["startX"],l["startY"]),(l["endX"],l["endY"])]
            for l2 in lines:
                if id(l2) in seen and l2["netName"]=="GND" and l2["layerId"]==1:
                    p2=[(l2["startX"],l2["startY"]),(l2["endX"],l2["endY"])]
                    if any(near(a,b,1.2) for a in pts for b in p2):
                        seen.add(id(l)); ch=True; break
        # also lines whose endpoints are inside the same pad as a seen line end
    out=[]
    for l in lines:
        if id(l) in seen:
            out.append(l)
    print(f"==== {des}.{num} island: {len(out)} lines")
    for l in sorted(out,key=lambda d:(d["layerId"])):
        print(f"   L{l['layerId']} w{l['width']:3d} ({l['startX']:.1f},{l['startY']:.1f})->({l['endX']:.1f},{l['endY']:.1f})")
    vs=[v for v in vias if v["netName"]=="GND" and any(near((v["centerX"],v["centerY"]),p,max(v["viaDiameter"]/2,3)) for l in out for p in ((l["startX"],l["startY"]),(l["endX"],l["endY"])))]
    print("   GND vias:",sorted({(round(v['centerX'],1),round(v['centerY'],1),v['viaDiameter']) for v in vs}))
    pp=sorted({(x["des"],x["num"]) for x in pads if x["net"]=="GND" and any(in_pad(p[0],p[1],x,2) for l in out for p in ((l["startX"],l["startY"]),(l["endX"],l["endY"])))})
    print("   GND pads touched:",pp)
for d,n in (("U4","12"),("RPD4","1"),("U5","12")):
    island(d,n)
