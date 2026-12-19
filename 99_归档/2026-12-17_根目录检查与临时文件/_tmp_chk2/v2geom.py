import json,sys,collections,math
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
D=load("LED驱动板-3_.epru")
# ---------- 1. component list (control PCB) ----------
ctrl=None
for u,d in D.items():
    if d["head"].get("docType")=="PCB":
        comps=[bd for t,h,bd in d["recs"] if t=="COMPONENT"]
        if len(comps)>50: ctrl=u
recs=D[ctrl]["recs"]
comps={}; attr=collections.defaultdict(dict)
for t,h,bd in recs:
    if t=="COMPONENT": comps[h.get("id")]=bd
    elif t=="ATTR" and isinstance(bd,dict): attr[bd.get("parentId")][bd.get("key")]=bd.get("value")
print("== comps:",len(comps))
for cid,c in sorted(comps.items(), key=lambda kv: attr[kv[0]].get("Designator","")):
    a=attr[cid]
    print(f"{a.get('Designator'):8s} ({float(c.get('x',0)):7.1f},{float(c.get('y',0)):7.1f}) ang={c.get('angle')} layer={c.get('layerId')} fp={a.get('Footprint')} name={a.get('Name')}")
# ---------- 2. outline / board rect ----------
for t,h,bd in recs:
    if t=="POLY" and isinstance(bd,dict):
        g=bd.get("polygon") or bd.get("points") or bd.get("path")
        print("POLY",bd.get("layerId"),bd.get("polyType") or bd.get("type"),str(bd)[:200])
print("== nets count:",len({bd.get('padNet') for t,h,bd in recs if t=='PAD_NET'}))
