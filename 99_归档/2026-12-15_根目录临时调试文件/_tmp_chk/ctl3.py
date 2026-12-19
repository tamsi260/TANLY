import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
cur=None; recs=[]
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
    if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); continue
    if cur=="000e899bbf339f4e": recs.append((h.get("type"),h,bd))
cnt=collections.Counter()
for t,h,bd in recs:
    if t=="PAD_NET": cnt[bd.get("padNet")]+=1
print("VREF_4 pads:",cnt.get("VREF_4")," GND pads:",cnt.get("GND"))
print("nets with VREF:",{k:v for k,v in cnt.items() if k and "VREF" in k})
# which comps have pads and their nets for U4/U5/RPD4
comps={h.get("id"):bd for t,h,bd in recs if t=="COMPONENT"}
for t,h,bd in recs:
    if t=="COMPONENT":
        try: a=json.loads(bd.get("attrs",{}).get("Designator",""))
        except Exception: a={}
        nm=a.get("name") if isinstance(a,dict) else None
        if nm in ("U4","U5","RPD4","U6"): print("comp",h.get("id"),nm,bd.get("x"),bd.get("y"))
for t,h,bd in recs:
    if t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str):
            try: hid=json.loads(hid)
            except Exception: continue
        if len(hid)>=3 and hid[1] in ("u4id","u5id"):
            pass
print("sample PAD_NET ids:",[json.loads(h.get("id"))[:3] if isinstance(h.get("id"),str) else h.get("id") for t,h,bd in recs if t=="PAD_NET"][:3])
