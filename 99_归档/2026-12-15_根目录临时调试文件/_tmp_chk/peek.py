import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
docs={}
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
    typ=h.get("type")
    if typ=="DOCHEAD":
        cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    docs.setdefault(cur,{"head":{},"recs":[]})["recs"].append((typ,h,bd))
for u,d in docs.items():
    pd=sum(1 for x in d["recs"] if x[0]=="PAD")
    nm=d["head"].get("title") or d["head"].get("name")
    if u in ("4c85113f2f6b52e8","000e899bbf339f4e"):
        print("PCB",u,d["head"].get("docType"),len(d["recs"]))
# show sample PAD_NET, COMPONENT, PAD recs in light board
d=docs["4c85113f2f6b52e8"]
seen=set()
for typ,h,bd in d["recs"]:
    if typ in ("PAD_NET","COMPONENT","PAD","PAD_PRIMITIVE") and typ not in seen:
        seen.add(typ)
        print("SAMPLE",typ,"h=",json.dumps(h,ensure_ascii=False)[:300],"bd=",json.dumps(bd,ensure_ascii=False)[:400])
# footprint docs list
for u,d in docs.items():
    if d["head"].get("docType") not in ("PCB","SCH_PAGE"):
        print("DOC",u,d["head"].get("docType"),len(d["recs"]))
        break
