import json,sys
sys.stdout.reconfigure(encoding="utf-8")
raw=open(r"x\LED驱动板.epru",encoding="utf-8-sig").read().split("\n")
R=[]
for i,l in enumerate(raw):
    if not l.strip(): continue
    h,b=l.split("||",1); b=b.rstrip("|\r\n ")
    h=json.loads(h); b=json.loads(b) if b not in ("","|") else {}
    R.append((i,h,b))
print("records",len(R))
out=[]
for (i,h,b) in R:
    if h.get("type")=="LINE" and b.get("netName"):
        xs=(b["startX"],b["endX"]); ys=(b["startY"],b["endY"])
        if max(xs)>=2150 and min(ys)>=1650 and max(ys)<=2350 and max(xs)<=2520:
            out.append((i,h["id"][:8],b["netName"],b["layerId"],b["startX"],b["startY"],b["endX"],b["endY"],b["width"]))
for o in sorted(out,key=lambda t:(t[2],t[1])): print(o)
print("---vias")
for (i,h,b) in R:
    if h.get("type")=="VIA" and b.get("centerX",0)>=2250 and abs(b.get("centerY",0)-2000)<=400:
        print((i,h["id"][:8],b["netName"],b["centerX"],b["centerY"],b["holeDiameter"],b["viaDiameter"]))
