import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
docs={}; cur=None
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    docs[cur]["recs"].append((h.get("type"),h,bd))
for u,d in docs.items():
    if d["head"].get("docType")!="FOOTPRINT": continue
    pads=[(h,bd) for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)]
    nums=sorted({bd.get("num") for h,bd in pads})
    print("FP",u,"name",d["head"].get("name") or d["head"].get("title"),"pads",len(pads),"nums",nums[:12])
    for h,bd in pads[:3]:
        print("   ",h.get("id"),{k:bd.get(k) for k in ("num","centerX","centerY","layerId","padAngle","relativeAngle","padOffsetX","padOffsetY")},bd.get("defaultPad"))
