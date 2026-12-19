import json,sys,math,collections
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
pins=collections.defaultdict(dict)  # des -> num -> net
for cid,c in comps.items():
    fp=fpof.get(cid)
    if fp not in fpp: continue
    for pid,bd in fpp[fp].items():
        pins[desig.get(cid,"?")][bd.get("num")]=padnet.get((cid,bd.get("num"),pid),"")
for k in ("U4","U5","U6","U3","RPD4","RPD3","R3","U7","U1","U2","R1","R2","RFB4","RG4","Q4"):
    if k in pins: print(k, {n:pins[k][n] for n in sorted(pins[k],key=lambda s:(len(s),s))})
print("--- J_MCU_L"); print(pins.get("J_MCU_L"))
print("--- J_MCU_R"); print(pins.get("J_MCU_R"))
net2=collections.defaultdict(list)
for d,pm in pins.items():
    for n,net in pm.items():
        if net: net2[net].append(d+"."+str(n))
print("nets",len(net2))
for net in ("VREF_4","GND","VREF_1","I2C_SCL","I2C_SDA","MUX_S0","MUX_S1","MUX_S2","MUX_EN_N","USART1_TX","USART1_RX"):
    print(net, sorted(net2.get(net,[])))
