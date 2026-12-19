import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
want={"f9f92af3269aaba2","35bb52f6a121461e","2045c626374cc6a4"}
cur=None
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
        cur=bd.get("uuid"); 
        if cur in want: print("=== DOC",cur,bd.get("docType"))
        continue
    if cur not in want: continue
    if h.get("type")=="PAD" and isinstance(bd,dict):
        dp=bd.get("defaultPad") or {}
        print("  PAD id",bd.get("id"),"num",bd.get("num"),"x",bd.get("centerX"),"y",bd.get("centerY"),"w",dp.get("width"),"h",dp.get("height"),"rel",bd.get("relativeAngle"))
    if h.get("type")=="FILL" and isinstance(bd,dict) and bd.get("layerId")==49:
        print("  MARK layer49 path",bd.get("path"))
    if h.get("type")=="POLY" and isinstance(bd,dict) and bd.get("layerId")==3:
        pts=bd.get("points") or []
        if pts: print("  SILK bbox",round(min(p["x"] for p in pts),1),round(max(p["x"] for p in pts),1),round(min(p["y"] for p in pts),1),round(max(p["y"] for p in pts),1))
