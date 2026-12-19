import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"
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
    if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    if cur: docs[cur]["recs"].append((h.get("type"),h,bd))
CB="000e899bbf339f4e"; recs=docs[CB]["recs"]
fps={u:d for u,d in docs.items() if d["head"].get("docType")=="FOOTPRINT"}
fpp={u:{h.get("id"):bd for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)} for u,d in fps.items()}
comps={}; desig={}; fpof={}
for t,h,bd in recs:
    if t=="COMPONENT": comps[h.get("id")]=bd
    elif t=="ATTR" and isinstance(bd,dict):
        if bd.get("key")=="Designator": desig[bd["parentId"]]=bd.get("value")
        elif bd.get("key")=="Footprint": fpof[bd["parentId"]]=bd.get("value")
padnet={}
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str): hid=json.loads(hid)
        padnet[(hid[1],hid[2],hid[3])]=bd.get("padNet")
pads=[]
for cid,c in comps.items():
    fp=fpof.get(cid)
    if fp not in fpp: continue
    for pid,bd in fpp[fp].items():
        pads.append({"des":desig.get(cid,"?"),"num":bd.get("num"),"net":padnet.get((cid,bd.get("num"),pid),"")})
bydes=collections.defaultdict(dict)
netmap=collections.defaultdict(list)
for q in pads:
    bydes[q["des"]][q["num"]]=q["net"]
    netmap[q["net"]].append(f"{q['des']}.{q['num']}")
for nm in ("J_MCU_R","J_MCU_L","J_EXP1","J_EXP2","J_TRIG"):
    print("==",nm)
    for num in sorted(bydes.get(nm,{}), key=lambda s:(len(s),s)):
        net=bydes[nm][num]
        others=[x for x in netmap.get(net,[]) if not x.startswith(nm+".")]
        print(f"  {nm} pin{num:>2}: {net!r:16s} -> {len(others)} pads: {','.join(others[:14])}")
