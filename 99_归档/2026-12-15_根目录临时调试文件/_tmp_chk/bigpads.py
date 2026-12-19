import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
p=sorted(G["pads"],key=lambda q:-(q["w"]*q["h"]))[:12]
for q in p: print(q["des"],q["num"],q["net"],q["layer"],round(q["w"],1),round(q["h"],1),q["ang"],round(q["x"],1),round(q["y"],1))
print("comps:",sorted({q["des"] for q in G["pads"]}))
