import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
print("--- top GND lines near U4.12/RPD4.1 (x2300-2680,y2030-2260)")
for l in G["lines"]:
    if l["layerId"]!=1: continue
    if not (2300<=l["startX"]<=2680 and 2300<=l["endX"]<=2680 and 2030<=l["startY"]<=2260 and 2030<=l["endY"]<=2260): continue
    print(l["netName"],round(l["startX"],1),round(l["startY"],1),"->",round(l["endX"],1),round(l["endY"],1),"w",l["width"])
print("--- vias near (2615,2100-2200) and (2600-2680,2120-2180)")
for v in G["vias"]:
    if 2590<=v["centerX"]<=2640 and 2100<=v["centerY"]<=2200:
        print(v["netName"],round(v["centerX"],1),round(v["centerY"],1),"d",v["viaDiameter"],"hole",v.get("holeDiameter"))
print("--- GND pads near")
for p in G["pads"]:
    if p["net"]=="GND" and 2560<=p["x"]<=2720 and 2000<=p["y"]<=2600 and p["layer"]==1:
        print(p["des"],p["num"],round(p["x"],1),round(p["y"],1),round(p["w"],1),round(p["h"],1))
