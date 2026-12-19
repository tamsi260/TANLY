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
for uuid in ("afcae1af20734edd","5b51cda07483267d"):
    recs=secs[uuid]
    print("====",uuid,len(recs),collections.Counter(str(h.get("type")) for h,bd in recs))
    for h,bd in recs:
        if h.get("type") in ("PIN","ATTR") and isinstance(bd,dict):
            if h.get("type")=="PIN" or bd.get("key") in ("NET","PinNumber","PinName","Designator"):
                print(h.get("type"), h.get("id"), json.dumps(bd,ensure_ascii=False)[:220])
