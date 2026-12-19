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
fppads={}
for u,d in D.items():
    if d["head"].get("docType")=="FOOTPRINT":
        fppads[u]={h.get("id"):(bd.get("num") if isinstance(bd,dict) else None) for t,h,bd in d["recs"] if t=="PAD"}
pn={}
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=json.loads(h.get("id")); pn[(hid[1],hid[2],hid[3])]=bd.get("padNet") or ""
pin={}
for cid,a in attr.items():
    d=a.get("Designator"); fp=a.get("Footprint")
    if not d or fp not in fppads: continue
    for pid,num in fppads[fp].items():
        pin[f"{d}.{num}"]=pn.get((cid,str(num),pid),"")
bynet=collections.defaultdict(list)
for k,v in pin.items():
    if v: bynet[v].append(k)
for n in ("3V3","5V","GND","12V_IN","V_COM"):
    print(n,len(bynet[n]),sorted(bynet[n]))
# schematic page: check C13 present and the VREF_4 labels
page="81f817f4de4c638f"
recs2=D[page]["recs"]
design=collections.defaultdict(set); nets=collections.defaultdict(set)
lab=collections.defaultdict(list)
for t,h,bd in recs2:
    if t=="ATTR" and isinstance(bd,dict):
        if bd.get("key")=="Designator": design[bd.get("parentId")].add(bd.get("value"))
        elif bd.get("key")=="NET": lab[bd.get("parentId")].append(bd.get("value"))
print("C13 in sch:",any("C13" in v for v in design.values()))
print("label groups count",len(lab),"multi-label groups:",[ (g,set(v)) for g,v in lab.items() if len(set(v))>1])
