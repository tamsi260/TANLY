import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
recs=[]; cur=None; page=None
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
        page=(bd or {}).get("uuid")
        continue
    if page=="81f817f4de4c638f":
        recs.append((h,bd,ln,l.rstrip()))
types=collections.Counter(h.get("type") for h,bd,_ in [(r[0],r[1],r[2]) for r in recs])
print(dict(types))
n=0
for h,bd,ln,l in recs:
    if h.get("type")=="PIN" and n<6:
        print(ln, l[:400]); n+=1
print("--- components sample ---")
n=0
for h,bd,ln,l in recs:
    if h.get("type")=="COMPONENT" and n<4:
        print(ln, l[:400]); n+=1
