import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; secs=collections.defaultdict(list)
for l in open(p,encoding="utf-8-sig"):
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
    secs[page].append((h,bd))
recs=secs["000e899bbf339f4e"]
# designator map from ATTR Designator parentId
des={}
for h,bd in recs:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="Designator":
        des[bd.get("parentId")]=bd.get("value")
groups=collections.defaultdict(dict)
for h,bd in recs:
    if h.get("type")=="PAD_NET":
        arr=json.loads(h.get("id"))
        groups[arr[1]][arr[2]]=bd.get("padNet")
for cid,d in groups.items():
    name=des.get(cid,cid)
    if name in ("U4","U5","U3","RPD4"):
        print(name, cid, {k:d[k] for k in sorted(d,key=lambda s:(len(s),s))})
