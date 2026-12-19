import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
recs=[]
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
    recs.append((h,bd))
# find COMPONENT records in schematic area with designators
for h,b in recs:
    if h.get("type")=="COMPONENT" and isinstance(b,dict) and "attrs" in b:
        a=b["attrs"]
        d=a.get("Designator") or a.get("designator")
        if d in ("U4","U5","U3","RPD4","U1","U2","U6","U7"):
            print("COMP",d, b.get("x"),b.get("y"),b.get("rotation") or b.get("angle"), b.get("partId") or b.get("symbolUuid"))
