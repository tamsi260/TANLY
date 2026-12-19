import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
docs={}; cur=None
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        cur=bd.get("uuid"); docs[cur]={"meta":bd}
        continue
    if cur is None: continue
    docs[cur].setdefault("recs",[]).append((h,bd))
for u,d in docs.items():
    name=d["meta"].get("name") or ""
    if "L1C1-LME" in name or "L1CU-CYN" in name or "L1CU-GRN" in name or "L1CU-PCA" in name:
        pads=[]; polys=[]
        for h,bd in d.get("recs",[]):
            if h.get("type")=="PAD" and isinstance(bd,dict): pads.append((bd.get("num"),bd.get("centerX"),bd.get("centerY"),bd.get("defaultPad",{}).get("width"),bd.get("defaultPad",{}).get("height")))
            if h.get("type")=="POLY" and isinstance(bd,dict): polys.append(bd)
        print(u, name, "type=",d["meta"].get("docType"))
        for q in sorted(pads): print("   pad",q)
        for q in polys[:3]:
            print("   poly layer",q.get("layerId"), str(q.get("path"))[:180])
