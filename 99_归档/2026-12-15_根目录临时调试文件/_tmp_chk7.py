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
    recs.append((h,bd,l.rstrip()))
print("total",len(recs))
# ATTR key NET value VREF_4 records
for h,b,l in recs:
    if h.get("type")=="ATTR" and isinstance(b,dict) and b.get("key")=="NET" and b.get("value")=="VREF_4":
        print("ATTR", l)
        pid=b.get("parentId")
        for h2,b2,l2 in recs:
            if h2.get("type")=="PIN" and h2.get("id")==pid:
                print("  PIN", l2)
            if h2.get("type")=="COMPONENT" and h2.get("id")==pid:
                print("  COMP", l2[:300])
