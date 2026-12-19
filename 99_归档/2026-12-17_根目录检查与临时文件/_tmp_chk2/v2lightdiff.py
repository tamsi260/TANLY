import json,sys,collections,glob
sys.stdout.reconfigure(encoding="utf-8")
def load(path):
    docs={}; cur=None
    for l in open(path,encoding="utf-8-sig"):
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
    return docs
def netmap(D, light):
    u=[u for u,d in D.items() if d["head"].get("docType")=="PCB" and (sum(1 for t,h,bd in d["recs"] if t=="COMPONENT")<50)==light][0]
    recs=D[u]["recs"]
    attr=collections.defaultdict(dict)
    for t,h,bd in recs:
        if t=="ATTR" and isinstance(bd,dict): attr[bd.get("parentId")][bd.get("key")]=bd.get("value")
    fp={}
    for d in D.values():
        if d["head"].get("docType")=="FOOTPRINT":
            fp[d["head"].get("uuid")]={h.get("id"):(bd.get("num") if isinstance(bd,dict) else None) for t,h,bd in d["recs"] if t=="PAD"}
    pn={}
    for t,h,bd in recs:
        if t=="PAD_NET":
            hid=json.loads(h.get("id")); pn[(hid[1],hid[2],hid[3])]=bd.get("padNet") or ""
    m={}
    for cid,a in attr.items():
        des=a.get("Designator"); f=a.get("Footprint")
        if not des or f not in fp: continue
        for pid,num in fp[f].items(): m[f"{des}.{num}"]=pn.get((cid,str(num),pid),"")
    return m
oldp=glob.glob(r"E:\比赛\挑战杯\99_归档\**\LED驱动板-3.epru",recursive=True)[0]
A=load(oldp); B=load("LED驱动板-3_.epru")
for light in (True,False):
    a,b=netmap(A,light),netmap(B,light)
    diffs=[(k,a.get(k),b.get(k)) for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
    print(("LIGHT" if light else "CTRL"),len(a),len(b),"diffs",len(diffs))
    for d in diffs[:40]: print("  ",d)
