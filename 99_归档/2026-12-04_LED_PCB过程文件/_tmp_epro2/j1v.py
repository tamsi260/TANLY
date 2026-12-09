import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
cents=[(1724.4,"J1_1"),(1803.2,"J1_2"),(1881.9,"J1_3"),(1960.6,"J1_4"),(2039.4,"J1_5"),(2118.1,"J1_6"),(2196.9,"J1_7"),(2275.6,"J1_8")]
hits=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="VIA": continue
    bd=json.loads(b.rstrip("|\r\n ")); x,y=bd["centerX"],bd["centerY"]; r=bd["viaDiameter"]/2
    if 2368-r <= x <= 2486+r:
        for cy,nm in cents:
            if abs(y-cy) <= 17.7+r: hits.append((nm,hd["id"],round(x,2),round(y,2),bd["netName"],bd["holeDiameter"],bd["viaDiameter"]))
print("vias touching J1 pads:",len(hits))
for h in hits: print(h)
