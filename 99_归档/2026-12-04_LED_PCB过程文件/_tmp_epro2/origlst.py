import json,sys
sys.stdout.reconfigure(encoding="utf-8")
O="x/LED\u9a71\u52a8\u677f.epru"
recs=[]
for l in open(O,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="LINE": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if bd.get("netName")=="V_COM" and bd.get("layerId")==1:
        recs.append((hd["id"],bd))
for r in recs: print(r[0],(round(r[1]["startX"],1),round(r[1]["startY"],1)),(round(r[1]["endX"],1),round(r[1]["endY"],1)),r[1]["width"])
print("count",len(recs))
