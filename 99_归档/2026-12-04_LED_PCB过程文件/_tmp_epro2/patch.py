import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump.json",encoding="utf-8-sig"))
REV=["D1","D2","D5","D6","D7","D8","D9","D10","D11","D12","D15","D16"]
for c in D["comps"]:
    if c["des"] in REV:
        cx,cy=c["x"],c["y"]; a=c["rot"]; c["rot"]=(a+180)%360
        for p in c["pins"]:
            dx,dy=p["x"]-cx,p["y"]-cy
            p["x"]=round(cx-dx,4); p["y"]=round(cy-dy,4); p["rot"]=(p["rot"]+180)%360
        d={p["num"]:p for p in c["pins"]}
        d["1"]["net"],d["3"]["net"]=d["3"]["net"],d["1"]["net"]
DROP={"7a46b304ff5154c8","e21da1fc84deb409"}
D["lines"]=[l for l in D["lines"] if l.get("id") not in DROP]
V=[(2400.0,1724.4),(2340.0,1724.4),(2330.0,1960.0),(2303.98,1964.93)]
for i in range(len(V)-1):
    D["lines"].append({"net":"V_COM","layer":2,"x1":V[i][0],"y1":V[i][1],"x2":V[i+1][0],"y2":V[i+1][1],"w":15,"id":"newvcom%d"%i})
D["vias"].append({"net":"V_COM","x":2400.0,"y":1724.4,"hole":10,"pad":18,"type":0})
# CH6_MID: layer1 bridge at y2000 + via (2400,2000)
for l in D["lines"]:
    if l["id"].startswith("8e4f7bcd"): l["x2"],l["y2"]=2350.0,2000.0
D["lines"]=[l for l in D["lines"] if not (l["id"].startswith("8771d4a0") or l["id"].startswith("3ad65a81"))]
D["lines"].append({"net":"CH6_MID","layer":1,"x1":2350.0,"y1":2000.0,"x2":2400.0,"y2":2000.0,"w":11,"id":"newch6a"})
D["lines"].append({"net":"CH6_MID","layer":2,"x1":2400.0,"y1":2000.0,"x2":2391.85,"y2":2029.98,"w":11,"id":"newch6b"})
D["vias"].append({"net":"CH6_MID","x":2400.0,"y":2000.0,"hole":10,"pad":18,"type":0})
# CH3_MID via97
for v in D["vias"]:
    if abs(v["x"]-2361.77)<0.6 and abs(v["y"]-1722.4)<0.6: v["x"],v["y"]=2360.0,1760.0
for l in D["lines"]:
    if l["id"].startswith("361dedfd"): l["x2"],l["y2"]=2360.0,1760.0
D["lines"]=[l for l in D["lines"] if not (l["id"].startswith("346edd59") or l["id"].startswith("575f224f"))]
D["lines"].append({"net":"CH3_MID","layer":2,"x1":2360.0,"y1":1760.0,"x2":2396.39,"y2":1774.59,"w":11,"id":"newch3a"})
for p in D["standalonePads"]:
    if p.get("num","").startswith("MH"): p["shape"]=["ELLIPSE",118,118]
n=0
for v in D["vias"]:
    if v["hole"]==10 and v["pad"]==18: v["hole"],v["pad"]=12,24; n+=1
print("enlarged",n,"lines",len(D["lines"]),"vias",len(D["vias"]))
json.dump(D,open("full_dump_fixed.json","w",encoding="utf-8"),ensure_ascii=False)
