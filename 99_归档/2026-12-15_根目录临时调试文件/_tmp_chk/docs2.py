import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
n=0
for ln,l in enumerate(open(p,encoding="utf-8-sig"),1):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    if h.get("type")=="DOCHEAD":
        b=t[i+2:]
        while b and b[-1] in "|": b=b[:-1]
        try: bd=json.loads(b) if b else None
        except Exception: bd=None
        print(ln, json.dumps(bd,ensure_ascii=False)[:300])
        n+=1
print("docs",n)
