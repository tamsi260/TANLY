import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]
# dedupe per (comp,num) keep net
seen={}
for p in pads:
    k=(p["comp"],p["num"])
    if k not in seen: seen[k]=p
by=collections.defaultdict(list)
for k,p in seen.items():
    by[p["net"]].append((p.get("des","?"),p["num"]))
print("=== nets with <=1 pad or empty")
for n,v in sorted(by.items()):
    if len(v)<=1: print(repr(n), v)
print("=== pads with empty net")
for k,p in sorted(seen.items()):
    if not p["net"]: print(p.get("des"),p["num"])
print("=== all nets count",len(by))
# pin counts per des
cnt=collections.defaultdict(int)
for p in seen.values(): cnt[p["des"]]+=1
print("des/pin counts:",dict(sorted(cnt.items())))
