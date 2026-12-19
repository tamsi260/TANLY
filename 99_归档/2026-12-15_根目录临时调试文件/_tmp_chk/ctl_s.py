import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
cur=None; n=0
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
    if cur!="000e899bbf339f4e": continue
    if h.get("type")=="COMPONENT" and n<3:
        n+=1; print("COMP",json.dumps(bd,ensure_ascii=False)[:900])
    if h.get("type")=="PAD_NET" and n<=1 and h.get("id"):
        print("PN",h.get("id"),json.dumps(bd,ensure_ascii=False)[:200])
