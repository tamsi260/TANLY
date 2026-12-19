import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
for d in ("J_MCU_L","J_MCU_R","J_EXP2","J_EXP1"):
    ps=[p for p in G["pads"] if p["des"]==d]
    print(d, "y-range", min(p["y"] for p in ps), max(p["y"] for p in ps))
    for p in sorted(ps,key=lambda q:-q["y"]): print("  num",p["num"],"net",p["net"],"y",round(p["y"],1),"x",round(p["x"],1))
