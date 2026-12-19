import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; secs=collections.defaultdict(list); doctypes={}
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
        page=(bd or {}).get("uuid"); doctypes[page]=(bd or {}).get("docType"); continue
    secs[page].append((h,bd))
pg="81f817f4de4c638f"
comps={}
for h,bd in secs[pg]:
    if h.get("type")=="COMPONENT":
        comps[h.get("id")]={"bd":bd,"sym":None,"des":None}
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("parentId") in comps:
        if bd.get("key")=="Symbol": comps[bd["parentId"]]["sym"]=bd.get("value")
        if bd.get("key")=="Designator": comps[bd["parentId"]]["des"]=bd.get("value")
for cid,c in comps.items():
    if c["des"]=="RPD4":
        print("RPD4 comp", cid, c["bd"]["x"], c["bd"]["y"], c["bd"].get("rotation"), "sym",c["sym"])
        # pin defs from symbol doc
        for h,bd in secs[c["sym"]]:
            if h.get("type")=="PIN": print("  sympin",h.get("id"),bd.get("x"),bd.get("y"),bd.get("rotation"))
            if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key") in ("Pin Number","Pin Name"):
                print("  attr",bd.get("parentId"),bd.get("key"),bd.get("value"))
print("--- lines near RPD4")
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        x1,y1,x2,y2=bd["startX"],bd["startY"],bd["endX"],bd["endY"]
        if min(abs(x1-890),abs(x2-890))<25 and min(abs(y1+130),abs(y2+130))<60:
            print("  ",bd["lineGroup"],(x1,y1),(x2,y2))
print("--- U4 comp")
for cid,c in comps.items():
    if c["des"]=="U4": print(c["bd"]["x"],c["bd"]["y"],c["bd"].get("rotation"),c["sym"])
print("--- lines near U4 pin12 (600,-275)")
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        x1,y1,x2,y2=bd["startX"],bd["startY"],bd["endX"],bd["endY"]
        if min(abs(x1-612),abs(x2-612))<30 and min(abs(y1+275),abs(y2+275))<10:
            print("  ",bd["lineGroup"],(x1,y1),(x2,y2))
