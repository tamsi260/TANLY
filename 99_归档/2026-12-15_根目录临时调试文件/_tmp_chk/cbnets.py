import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]
by=collections.defaultdict(list)
for q in pads: by[q["net"] or "(no-net)"].append((q["des"],q["num"]))
for n,v in sorted(by.items(), key=lambda kv:len(kv[1])):
    if len(v)<=2: print(f"{n:12s} {len(v)} {v}")
print("pads with no net:",sum(1 for q in pads if not q["net"]))
print("pad count by component:", collections.Counter(q["des"] for q in pads).most_common(5))
