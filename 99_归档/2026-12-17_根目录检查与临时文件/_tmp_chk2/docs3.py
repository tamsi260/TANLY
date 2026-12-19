import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk2\LED驱动板-3_.epru"
docs={}; cur=None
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
    if h.get("type")=="DOCHEAD":
        cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    if cur: docs[cur]["recs"].append((h.get("type"),h,bd))
for u,d in docs.items():
    hd=d["head"]
    print(u, hd.get("docType"), hd.get("sheetName") or hd.get("name") or "", "recs",len(d["recs"]))
json.dump({u:{"head":d["head"],"recs":d["recs"]} for u,d in docs.items()},open("docs_meta.json","w",encoding="utf-8"),default=str)
