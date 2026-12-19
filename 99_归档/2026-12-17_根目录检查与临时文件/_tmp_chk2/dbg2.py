import json,sys,collections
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
ctrl=[u for u,d in D.items() if d["head"].get("docType")=="PCB" and sum(1 for t,h,bd in d["recs"] if t=="COMPONENT")>50][0]
recs=D[ctrl]["recs"]
attr=collections.defaultdict(dict)
for t,h,bd in recs:
    if t=="ATTR" and isinstance(bd,dict): attr[bd.get("parentId")][bd.get("key")]=bd.get("value")
# find C13 comp id
c13=[cid for cid,a in attr.items() if a.get("Designator")=="C13"]
print("C13 cid",c13,"attr:",attr.get(c13[0]) if c13 else None)
fp=attr[c13[0]].get("Footprint")
print("fp",fp,"in docs?",fp in D, D.get(fp,{}).get("head"))
if fp in D:
    pads=[(h.get("id"),bd.get("num")) for t,h,bd in D[fp]["recs"] if t=="PAD"]
    print("pads",pads[:5],len(pads))
pn={}
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=json.loads(h.get("id")); pn[(hid[1],hid[2],hid[3])]=bd.get("padNet")
print("pn keys sample:",list(pn)[:3])
print("C13 pn:",[(k,v) for k,v in pn.items() if k[0]==c13[0]])
