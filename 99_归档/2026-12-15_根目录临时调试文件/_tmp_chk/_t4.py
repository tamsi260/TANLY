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
# find Designator attrs: print components with Designator
des={}
attr_by_parent={}
for h,b in recs:
    if h.get("type")=="ATTR" and isinstance(b,dict):
        pid=b.get("parentId")
        attr_by_parent.setdefault(pid,{})[b.get("key")]=b.get("value")
for h,b in recs:
    if h.get("type")=="COMPONENT":
        cid=h["id"].split("e")[0] if "e" in h["id"] else h["id"]
        a=attr_by_parent.get(cid,{})
        if a.get("Designator") in ("J_MCU_L","J_MCU_R","J_PWR","J_TRIG","J_EXP1","J_EXP2"):
            print("COMP",a.get("Designator"),"id",h["id"],"cid",cid,"x",b["x"],"y",b["y"],"ang",b["angle"],"fp",a.get("Footprint"))
    if h.get("type")=="COMPONENT":
        pass
# list a PAD record type with id containing e and see
for h,b in recs:
    if h.get("type")=="PAD" and "e" in h.get("id","") and not h["id"].startswith("placeholder"):
        print("PADrec",h["id"],json.dumps(b,ensure_ascii=False)[:200])
