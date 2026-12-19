import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
T={"U4.12":(2345.0,2207.7),"RPD4.1":(2600.6,2050.0),"U5.12":(2864.4,2770.2),"U5.11":(2890.0,2770.2)}
for n,(x,y) in T.items():
    print("==",n)
    for v in G["vias"]:
        d=math.hypot(v["centerX"]-x,v["centerY"]-y)
        if d<90: print("   via",v["netName"],round(v["centerX"],1),round(v["centerY"],1),"d",v["viaDiameter"],"dist",round(d,1))
print("== bottom-layer lines within 60 mil of T")
for l in G["lines"]:
    if l["layerId"]!=2: continue
    for n,(x,y) in T.items():
        # distance point-to-segment
        x1,y1,x2,y2=l["startX"],l["startY"],l["endX"],l["endY"]
        dx,dy=x2-x1,y2-y1
        t=0 if (dx==0 and dy==0) else max(0,min(1,((x-x1)*dx+(y-y1)*dy)/(dx*dx+dy*dy)))
        d=math.hypot(x-(x1+t*dx),y-(y1+t*dy))
        if d<60:
            print(n,l["netName"],round(x1,1),round(y1,1),"->",round(x2,1),round(y2,1),"w",l["width"],"dist",round(d,1)); break
