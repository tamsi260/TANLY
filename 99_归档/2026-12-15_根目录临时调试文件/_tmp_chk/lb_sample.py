import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; recs=[]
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
        page=(bd or {}).get("uuid"); continue
    if page=="4c85113f2f6b52e8": recs.append((ln,h,bd))
c=collections.Counter(h.get("type") for _,h,_ in recs)
print(c)
# sample component/pad/pad_net records
n=0
for ln,h,bd in recs:
    if h.get("type") in ("COMPONENT","PAD","PAD_NET","LINE","VIA"):
        print(ln,h.get("type"),h.get("id"),json.dumps(bd,ensure_ascii=False)[:260])
        n+=1
        if n>28: break
