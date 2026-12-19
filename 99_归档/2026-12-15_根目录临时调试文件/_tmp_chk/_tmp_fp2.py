import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
want={"f9f92af3269aaba2","35bb52f6a121461e"}
cur=None; secs=collections.defaultdict(list); metas={}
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
        cur=bd.get("uuid"); metas[cur]=bd; continue
    if cur in want: secs[cur].append((h,bd))
for u in want:
    print("=== doc",u, metas[u])
    ty=collections.Counter(h["type"] for h,_ in secs[u])
    print("   types:",dict(ty))
    for h,bd in secs[u]:
        if h.get("type") in ("PAD",) and isinstance(bd,dict):
            print("   PAD",bd.get("num"),"x",bd.get("centerX"),"y",bd.get("centerY"),"w",(bd.get("defaultPad") or {}).get("width"),"h",(bd.get("defaultPad") or {}).get("height"),"ang",bd.get("padAngle"))
    for h,bd in secs[u]:
        if h.get("type")=="POLY" and isinstance(bd,dict):
            lay=bd.get("layerId"); path=bd.get("path")
            if lay in (3,4,13,48,49,50):
                print("   POLY layer",lay,str(path)[:200])
