import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]; lines=G["lines"]
for des in ("C10","C11","U5","U6","RPD4","U4"):
    print("==",des)
    for q in pads:
        if q["des"]==des: print("  pad",q["num"],q["net"],round(q["x"],1),round(q["y"],1),round(q["w"],1),round(q["h"],1),q["ang"],"layer",q["layer"])
def near(px,py,lim=60):
    out=[]
    for l in lines:
        if l["layerId"]!=1: continue
        for (a,b) in ((l["startX"],l["startY"]),(l["endX"],l["endY"])):
            if math.hypot(a-px,b-py)<=lim: out.append((l["netName"],l["startX"],l["startY"],l["endX"],l["endY"],l["width"]))
    return out
for n,(x,y) in {"U5.12":(2864.4,2770.2),"U5.11":(2890,2770.2),"U4.12":(2345,2207.7),"RPD4.1":(2600.6,2050)}.items():
    print("== lines near",n); 
    for t in near(x,y,40): print("   ",t)
