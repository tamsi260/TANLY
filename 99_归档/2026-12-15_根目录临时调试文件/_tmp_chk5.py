import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
n=0
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "|": b=b[:-1]
    if h.get("type")=="COMPONENT":
        try: bd=json.loads(b)
        except Exception: bd=None
        if isinstance(bd,dict) and "attrs" in bd:
            a=bd["attrs"]
            des=a.get("Designator") or a.get("designator")
            if des:
                print(json.dumps({"id":h.get("id"),"partId":bd.get("partId"),"attrs":{k:a[k] for k in a if "sign" in k or "Name" in k or "Value" in k or "UUID" in k},"x":bd.get("x"),"y":bd.get("y"),"rot":bd.get("rotation"),"sym":bd.get("symbolUuid")},ensure_ascii=False))
                n+=1
                if n>=6: break
