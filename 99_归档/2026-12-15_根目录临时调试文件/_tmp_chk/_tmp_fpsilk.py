import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
cur=None; sec=None
fps={}
for l in open(P,encoding="utf-8-sig"):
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
        cur=bd; sec={"pads":[],"silk":[],"title":None}; fps[bd.get("uuid")]=sec; continue
    if cur is None or cur.get("docType")!="FOOTPRINT": continue
    if h.get("type")=="META" and isinstance(bd,dict): sec["title"]=bd.get("title")
    if h.get("type")=="PAD" and isinstance(bd,dict):
        dp=bd.get("defaultPad") or {}
        sec["pads"].append((bd.get("id"),bd.get("num"),bd.get("centerX"),bd.get("centerY"),dp.get("width"),dp.get("height"),bd.get("relativeAngle")))
    if h.get("type")=="POLY" and isinstance(bd,dict) and bd.get("layerId")==3 and bd.get("points"):
        pts=[(p["x"],p["y"]) for p in bd["points"]]
        sec["silk"].append((round(min(p[0] for p in pts),1),round(max(p[0] for p in pts),1),round(min(p[1] for p in pts),1),round(max(p[1] for p in pts),1)))
    if h.get("type")=="FILL" and isinstance(bd,dict) and bd.get("layerId")==49:
        sec["silk"].append(("fill49",bd.get("centerX"),bd.get("centerY"),bd.get("width"),bd.get("height")))
for u,s in fps.items():
    if any(p[0] in ("e6","e10") for p in s["pads"]):
        print("===",u,s["title"])
        for p in s["pads"]: print("  pad",p)
        print("  silk:",s["silk"][:8])
