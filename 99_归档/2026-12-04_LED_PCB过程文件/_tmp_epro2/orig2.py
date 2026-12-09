import json,sys
sys.stdout.reconfigure(encoding="utf-8")
O="x/LED\u9a71\u52a8\u677f.epru"
for l in open(O,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if hd.get("type")!="LINE": continue
    if bd.get("netName")=="V_COM" and bd.get("layerId")==2:
        if 1940<max(bd["startY"],bd["endY"])<2020 and 2250<min(bd["startX"],bd["endX"])<2330:
            print("VCOM L2",hd["id"],(round(bd["startX"],1),round(bd["startY"],1)),(round(bd["endX"],1),round(bd["endY"],1)),bd["width"])
    if bd.get("netName")=="CH4_N":
        print("CH4N",bd.get("layerId"),hd["id"],(round(bd["startX"],1),round(bd["startY"],1)),(round(bd["endX"],1),round(bd["endY"],1)),bd["width"])
