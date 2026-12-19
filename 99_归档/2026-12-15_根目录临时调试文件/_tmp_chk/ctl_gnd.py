import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]
lines=G["lines"]; vias=G["vias"]
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
def in_pad(x,y,q,tol=1.0):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=x-q["x"],y-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    return abs(lx)<=q["w"]/2+tol and abs(ly)<=q["h"]/2+tol
targets=[q for q in pads if (q["des"],q["num"]) in (("U4","12"),("U5","12"),("RPD4","1"),("RPD4","2"),("U5","11"),("U6","11"),("U6","12"))]
for q in targets:
    print("==",q["des"],q["num"],"pad",(round(q["x"],1),round(q["y"],1)),q["w"],"x",q["h"],"ang",q["ang"],"net",q["net"])
    for l in lines:
        if l["netName"]!="GND": continue
        for x,y,ly in ((l["startX"],l["startY"],l["layerId"]),(l["endX"],l["endY"],l["layerId"])):
            if in_pad(x,y,q,2.0):
                print(f"   GND line L{ly} {(round(l['startX'],1),round(l['startY'],1))}->{(round(l['endX'],1),round(l['endY'],1))} w{l['width']}")
                break
    for v in vias:
        if v["netName"]!="GND": continue
        # via inside pad or within 15 mil
        if in_pad(v["centerX"],v["centerY"],q,0):
            print("   GND via IN PAD",(round(v["centerX"],1),round(v["centerY"],1)),v["viaDiameter"],v["holeDiameter"])
print("--- all GND vias within 40 mil of the pads")
for q in targets:
    for v in vias:
        if v["netName"]=="GND" and math.hypot(v["centerX"]-q["x"],v["centerY"]-q["y"])<40:
            print("  ",q["des"],q["num"],"via",(round(v["centerX"],1),round(v["centerY"],1)),"d",v["viaDiameter"],"hole",v["holeDiameter"])
