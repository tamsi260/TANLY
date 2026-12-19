import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]
by=collections.defaultdict(list)
for p in pads:
    by[p["des"]].append((p["num"],p["net"],round(p["x"],0),round(p["y"],0),p["layer"]))
for d in sorted(by):
    if d.startswith("C") and d[1:].isdigit():
        print(d, sorted(by[d]))
