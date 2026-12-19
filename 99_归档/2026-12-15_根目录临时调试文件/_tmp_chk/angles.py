import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
# summarize: which LED components are rotated (fix) vs -3, and list per-channel reversed set
# and confirm CPL matches -3 angles (already printed). Also check footprint per LED type in -3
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
    if cur=="4c85113f2f6b52e8": recs.append((h.get("type"),h,bd))
for t,h,bd in recs:
    if t=="COMPONENT":
        try: dn=json.loads(bd.get("attrs",{}).get("DeviceName","{}")).get("name","?")
        except Exception: dn="?"
        if dn.startswith("L1C") or dn.startswith("WAFER"):
            print(f"{dn:22s} angle={bd.get('angle')}")
