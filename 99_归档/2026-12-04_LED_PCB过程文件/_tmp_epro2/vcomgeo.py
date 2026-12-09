import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")=="VIA" and bd.get("netName")=="V_COM":
        print("VIA",(round(bd["centerX"],1),round(bd["centerY"],1)),bd["viaDiameter"])
print("--- layer2 V_COM segments ---")
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")!="LINE": continue
    if bd.get("netName")=="V_COM" and bd.get("layerId")==2:
        print(" ",(round(bd["startX"],1),round(bd["startY"],1)),(round(bd["endX"],1),round(bd["endY"],1)),bd["width"])
