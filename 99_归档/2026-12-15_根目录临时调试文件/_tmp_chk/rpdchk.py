import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
for q in G["pads"]:
    if q["des"].startswith("RPD") or q["des"] in ("R3","R1","R2"):
        print(q["des"],q["num"],q["net"],round(q["x"],1),round(q["y"],1))
