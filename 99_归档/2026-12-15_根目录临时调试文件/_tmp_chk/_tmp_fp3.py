import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
want={"f9f92af3269aaba2","35bb52f6a121461e"}
cur=None; secs=collections.defaultdict(list)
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
        cur=bd.get("uuid"); continue
    if cur in want: secs[cur].append((h,bd))
for u in want:
    print("===",u)
    for h,bd in secs[u]:
        if h.get("type")=="FILL" and isinstance(bd,dict):
            print("  FILL layer",bd.get("layerId"),str(bd.get("path"))[:150])
        if h.get("type")=="ATTR" and isinstance(bd,dict):
            print("  ATTR",bd.get("key"),bd.get("value"),bd.get("x"),bd.get("y"))
