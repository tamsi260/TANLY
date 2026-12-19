import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
types=collections.Counter()
docs=[]
for l in open(p,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.strip()
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    ty=h.get("type"); types[ty]+=1
    if ty=="DOCHEAD":
        try:
            b=json.loads(t[i+2:].rstrip("|"))
            docs.append((b.get("docType"),b.get("id") or h.get("id"),b.get("title") or b.get("name"),b.get("uuid")))
        except Exception as e: docs.append(("ERR",str(e)))
print(types)
for d in docs: print(d)
