import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"; sec=None; recs=[]
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:].rstrip("|")
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": sec=(bd or {}).get("uuid"); continue
    if sec=="000e899bbf339f4e": recs.append((h,bd))
at={}
for h,b in recs:
    if h.get("type")=="ATTR" and isinstance(b,dict) and b.get("key")=="Designator":
        at[b.get("parentId")]=b.get("value")
print("designators:",len(at))
comps=[(h,b) for h,b in recs if h.get("type")=="COMPONENT"]
for h,b in comps:
    d=at.get(h.get("id")) or at.get(h["id"].split("e")[0])
    if d and d.startswith("J_"): print("J",d,h["id"],b["x"],b["y"],b["angle"])
# Also check where MCU headers are: search Designator values containing MCU
for k,v in at.items():
    if "MCU" in v: print("found",v,k)
