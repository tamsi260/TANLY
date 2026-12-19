import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
npin=nwire=0
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    if h.get("type")=="PIN" and npin<5:
        print("PIN", l[:400].rstrip()); npin+=1
    if h.get("type")=="WIRE" and nwire<5:
        print("WIRE", l[:600].rstrip()); nwire+=1
    if npin>=5 and nwire>=5: break
