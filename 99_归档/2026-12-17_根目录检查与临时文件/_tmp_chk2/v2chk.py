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
        fppads[u]={bd.get("num"):bd for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)}
pn={}
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str): hid=json.loads(hid)
        pn[(hid[1],hid[2],hid[3])]=bd.get("padNet") or ""
pin={}
for cid,a in attr.items():
    d=a.get("Designator"); fp=a.get("Footprint")
    if not d or fp not in fppads: continue
    for pid,bd in fppads[fp].items():
        n=bd.get("num")
        pin[f"{d}.{n}"]=pn.get((cid,n,pid),"")
bynet=collections.defaultdict(list)
for k,v in pin.items():
    if v: bynet[v].append(k)
print("== singleton nets:",[(n,v) for n,v in sorted(bynet.items()) if len(v)==1])
print("== empty-net pins:",sorted(k for k,v in pin.items() if not v))
for n in ("I2C_SCL","I2C_SDA","USART1_TX","USART1_RX","CH340_TXD","CH340_RXD","USB_DP","USB_DM","USB_VBUS","CH340_V3","VREF_1","VREF_2","VREF_3","VREF_4","VREF_5","VREF_6","VREF_7","MUX_S0","MUX_S1","MUX_S2","MUX_EN_N","TRIG_OUT","TRIG_IN","3V3","5V","12V_IN","V_COM"):
    print(f"{n:10s} = {sorted(bynet.get(n,[]))[:12]}{' ...' if len(bynet.get(n,[]))>12 else ''} ({len(bynet.get(n,[]))})")
# light board unchanged? compare to V1
oldp=r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\LED驱动板-3.epru"
A=load(oldp)
def lightinfo(docs):
    u=[u for u,d in docs.items() if d["head"].get("docType")=="PCB" and sum(1 for t,h,bd in d["recs"] if t=="COMPONENT")<50][0]
    recs=docs[u]["recs"]
    attr=collections.defaultdict(dict)
    for t,h,bd in recs:
        if t=="ATTR" and isinstance(bd,dict): attr[bd.get("parentId")][bd.get("key")]=bd.get("value")
    fp={}
    for d in docs.values():
        if d["head"].get("docType")=="FOOTPRINT": fp[d["head"].get("uuid")]={bd.get("num"):1 for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)}
    pn={}
    for t,h,bd in recs:
        if t=="PAD_NET":
            hid=h.get("id")
            if isinstance(hid,str): hid=json.loads(hid)
            pn[(hid[1],hid[2],hid[3])]=bd.get("padNet") or ""
    m={}
    for cid,a in attr.items():
        if a.get("Footprint") not in fp: continue
        for num in fp[a["Footprint"]]: m[f"{a.get('Designator')}.{num}"]=pn.get((cid,num,None),"")
    return m
la,lb=lightinfo(A),lightinfo(D)
print("== light board pins old/new:",len(la),len(lb),"diffs:",[(k,la.get(k),lb.get(k)) for k in sorted(set(la)|set(lb)) if la.get(k)!=lb.get(k)][:10])
