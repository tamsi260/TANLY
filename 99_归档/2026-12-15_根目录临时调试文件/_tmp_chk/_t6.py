import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
sec=None; docs=[]; recs_by={}
cur=None
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:].rstrip("|")
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        bd=bd or {}
        sec=bd.get("uuid"); docs.append((sec,bd)); recs_by[sec]=[]; continue
    if sec and sec in recs_by: recs_by[sec].append((h,bd))
for u,b in docs:
    print(u, b.get("docType"), (b.get("name") or "")[:40], len(recs_by.get(u,[])))
