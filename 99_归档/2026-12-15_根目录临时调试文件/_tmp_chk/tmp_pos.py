import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
d=collections.defaultdict(list)
for p in G["pads"]:
    d[p["des"]].append(p)
for k in ("J_PWR","J_USB","J_MCU_L","J_MCU_R","J_TRIG","J_LED","J_EXP1","J_EXP2"):
    xs=[p["x"] for p in d[k]]; ys=[p["y"] for p in d[k]]
    print(k, "x",round(min(xs),0),round(max(xs),0),"y",round(min(ys),0),round(max(ys),0),"n",len(d[k]))
