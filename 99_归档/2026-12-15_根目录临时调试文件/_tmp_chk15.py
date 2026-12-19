import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; secs=collections.defaultdict(list)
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
        page=(bd or {}).get("uuid"); continue
    secs[page].append((h,bd))
for page in ("000e899bbf339f4e","81f817f4de4c638f"):
    recs=secs[page]
    print("====",page)
    for h,bd in recs:
        if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("value") in ("U4","U5","RPD4","U3"):
            print("ATTR", bd.get("key"), bd.get("value"), "parentId", bd.get("parentId"), "x",bd.get("x"),"y",bd.get("y"))
    # also check all ATTR keys containing Design in that section
    keys=collections.Counter(bd.get("key") for h,bd in recs if h.get("type")=="ATTR" and isinstance(bd,dict))
    print("ATTR keys:", [k for k in keys if k and ("esign" in k or "ames" in k or k=="NET")][:20])
