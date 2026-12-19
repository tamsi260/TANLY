import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
for d in ("U4","U3","Q1","RPD1","U1","U2","U5","U6","Q3","Q4"):
    ps=[p for p in G["pads"] if p["des"]==d]
    print(d, [(p["num"],p["net"],round(p["x"],1),round(p["y"],1)) for p in ps][:20])
