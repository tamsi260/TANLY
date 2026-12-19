import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
ids={"4c8368273c2323a4","ea6e52820686e0b0","d489322bccc8857a"}
recs=[]
byid={}
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    recs.append((h,l.rstrip()))
    byid[h.get("id")]=h
for i in ids:
    h=byid.get(i)
    print(i,"->",h.get("type") if h else None)
    if h:
        # find record line
        for hh,ll in recs:
            if hh.get("id")==i: print(ll[:600]); break
