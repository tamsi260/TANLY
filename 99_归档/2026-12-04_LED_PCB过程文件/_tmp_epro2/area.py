import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
X0,X1,Y0,Y1=2280,2430,1700,1905
print("=== layer2 tracks in box ===")
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="LINE": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if bd.get("layerId")!=2 or bd.get("netName")=="V_COM": continue
    sx,sy,ex,ey=bd["startX"],bd["startY"],bd["endX"],bd["endY"]
    if max(sx,ex)<X0 or min(sx,ex)>X1 or max(sy,ey)<Y0 or min(sy,ey)>Y1: continue
    print(" ",bd["netName"],(round(sx,1),round(sy,1)),(round(ex,1),round(ey,1)),bd["width"])
print("=== vias in box (all nets) ===")
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="VIA": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if X0<bd["centerX"]<X1 and Y0<bd["centerY"]<Y1:
        print(" ",bd["netName"],(round(bd["centerX"],1),round(bd["centerY"],1)),bd["viaDiameter"],bd["holeDiameter"])
print("=== layer1 tracks in box (non V_COM) ===")
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="LINE": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if bd.get("layerId")!=1 or bd.get("netName")=="V_COM": continue
    sx,sy,ex,ey=bd["startX"],bd["startY"],bd["endX"],bd["endY"]
    if max(sx,ex)<X0 or min(sx,ex)>X1 or max(sy,ey)<Y0 or min(sy,ey)>Y1: continue
    print(" ",bd["netName"],(round(sx,1),round(sy,1)),(round(ex,1),round(ey,1)),bd["width"])
