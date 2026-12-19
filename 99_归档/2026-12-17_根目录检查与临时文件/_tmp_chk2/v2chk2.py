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
print("== pins:",len(pin),"nets:",len(bynet),"empty:",sorted(k for k,v in pin.items() if not v))
print("== singleton nets:",[(n,v) for n,v in sorted(bynet.items()) if len(v)==1])
for n in ("I2C_SCL","I2C_SDA","USART1_TX","USART1_RX","CH340_TXD","CH340_RXD","USB_DP","USB_DM","USB_VBUS","CH340_V3","VREF_1","VREF_2","VREF_3","VREF_4","VREF_5","VREF_6","VREF_7","MUX_S0","MUX_S1","MUX_S2","MUX_EN_N","TRIG_OUT","TRIG_IN"):
    print(f"{n:10s} = {sorted(bynet.get(n,[]))}")
print("3V3:",len(bynet.get('3V3',[])),"5V:",len(bynet.get('5V',[])),"GND:",len(bynet.get('GND',[])),"12V_IN:",len(bynet.get('12V_IN',[])),"V_COM:",len(bynet.get('V_COM',[])))
