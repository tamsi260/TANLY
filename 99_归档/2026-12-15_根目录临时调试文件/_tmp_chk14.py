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
for page in ("000e899bbf339f4e",):
    recs=secs[page]
    print(page, len(recs), collections.Counter(str(h.get("type")) for h,bd in recs))
    n=0
    for h,bd in recs:
        if h.get("type")=="COMPONENT" and n<2:
            print(json.dumps(bd,ensure_ascii=False)[:500]); n+=1
    n=0
    for h,bd in recs:
        if h.get("type")=="PAD_NET" and n<3:
            print("PAD_NET", json.dumps(h,ensure_ascii=False), json.dumps(bd,ensure_ascii=False)[:200]); n+=1
