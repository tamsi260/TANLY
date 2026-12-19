import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
cur=None; recs=[]
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); continue
    if cur=="000e899bbf339f4e": recs.append((h.get("type"),h,bd))
keys=collections.Counter()
for t,h,bd in recs:
    if t=="COMPONENT": keys.update(bd.get("attrs",{}).keys())
print("attr keys",keys)
# ATTR records?
at=[bd for t,h,bd in recs if t=="ATTR"]
print("ATTR count",len(at), at[:6] if at else None)
# types
print(collections.Counter(t for t,h,bd in recs))
# STRING records?
st=[(h,bd) for t,h,bd in recs if t=="STRING"]
print("STRING",len(st))
for h,bd in st[:8]: print("  ",json.dumps(bd,ensure_ascii=False)[:200])
