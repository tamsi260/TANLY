import json,sys,collections,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("lb3_geom.json",encoding="utf-8"))
pads=G["pads"]
by=collections.defaultdict(dict)
for p in pads:
    by[p["comp"]][p["num"]]=(p["net"],round(p["x"],1),round(p["y"],1))
# map comp id -> name
nm={}
for p in pads: nm[p["comp"]]=p["name"]
for cid,d in sorted(by.items(),key=lambda kv:nm[kv[0]]):
    print(f"{nm[cid]:26s} " + " ".join(f"{k}={v[0]}@{v[1]},{v[2]}" for k,v in sorted(d.items())))
