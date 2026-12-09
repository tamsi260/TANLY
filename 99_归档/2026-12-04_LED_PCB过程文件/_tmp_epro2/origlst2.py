import json,sys
sys.stdout.reconfigure(encoding="utf-8")
O="x/LED\u9a71\u52a8\u677f.epru"
recs=[]
for l in open(O,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n")
    if not t.startswith("{"): continue
    try:
        i=t.index("||")
    except ValueError:
        continue
    h=t[:i]; b=t[i+2:]
    try:
        hd=json.loads(h)
    except Exception:
        continue
    if hd.get("type")!="LINE": continue
    bt=b
    while bt and bt[-1] in "| \r\n": bt=bt[:-1]
    try:
        bd=json.loads(bt)
    except Exception:
        continue
    if bd.get("netName")=="V_COM" and bd.get("layerId")==1:
        recs.append((hd["id"],bd))
for r in recs: print(r[0],(round(r[1]["startX"],1),round(r[1]["startY"],1)),(round(r[1]["endX"],1),round(r[1]["endY"],1)),r[1]["width"])
print("count",len(recs))
