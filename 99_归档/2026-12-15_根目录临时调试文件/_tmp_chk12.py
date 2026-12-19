import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
secs=[]; cur=None
for ln,l in enumerate(open(p,encoding="utf-8-sig"),1):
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
        cur={"doc":(bd or {}).get("docType"),"uuid":(bd or {}).get("uuid"),"start":ln,"recs":[]}
        secs.append(cur)
    elif cur is not None:
        cur["recs"].append((h,bd,ln))
for s in secs:
    if s["doc"] in ("SCH","SCH_PAGE"):
        types=collections.Counter(h.get("type") for h,bd,_ in s["recs"])
        print(s["doc"], s["uuid"], "line", s["start"], "nrec", len(s["recs"]), dict(types))
