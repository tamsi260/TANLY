import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
for des in ("J_MCU_L","J_MCU_R"):
    ps=[p for p in G["pads"] if p["des"]==des]
    ps.sort(key=lambda p:int(p["num"]))
    print("==",des,"pads",len(ps))
    for p in (ps[0],ps[1],ps[-2],ps[-1]):
        print(f"  pin{p['num']:>2} ({p['x']:.1f},{p['y']:.1f}) net={p['net']}")
    xs=[p["x"] for p in ps]; ys=[p["y"] for p in ps]
    print("  x range",min(xs),max(xs),"y range",min(ys),max(ys))
