import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
print("--- top lines near U5.12 (x 2700-2950, y 2650-2950)")
for l in G["lines"]:
    if l["layerId"]!=1: continue
    if 2700<=l["startX"]<=2950 and 2700<=l["endX"]<=2950 and 2650<=l["startY"]<=2950 and 2650<=l["endY"]<=2950:
        print(l["netName"],round(l["startX"],1),round(l["startY"],1),"->",round(l["endX"],1),round(l["endY"],1),"w",l["width"])
print("--- pads near")
for p in G["pads"]:
    if 2800<=p["x"]<=2950 and 2700<=p["y"]<=2900:
        print(p["des"],p["num"],p["net"],round(p["x"],1),round(p["y"],1),round(p["w"],1),round(p["h"],1),p["ang"])
