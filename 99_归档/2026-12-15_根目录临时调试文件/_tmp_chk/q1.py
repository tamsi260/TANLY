import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
# parse: line = header||body|  ; track doc context
doc=None; comps={}; pads=[]; padnet={}
for l in open(P,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": doc=(bd or {}).get("uuid"); continue
    if doc!="000e899bbf339f4e": continue
    ty=h.get("type")
    if ty=="COMPONENT" and isinstance(bd,dict):
        comps[h.get("id")]=bd
    elif ty=="PRIMITIVE" and isinstance(bd,dict) and bd.get("type")=="PAD":
        pads.append((h.get("id"),bd))
print("comps:",len(comps),"pads:",len(pads))
# find comps by designator
des={cid:(bd.get("attrs",{}).get("Designator") or bd.get("designator") or bd.get("attrs",{}).get("designator")) for cid,bd in comps.items()}
inv={v:k for k,v in des.items() if v}
print("J_MCU_R:",inv.get("J_MCU_R"),"J_MCU_L:",inv.get("J_MCU_L"))
for nm in ("J_MCU_R","J_MCU_L"):
    cid=inv.get(nm)
    print("==",nm,cid)
    for pid,bd in pads:
        if bd.get("componentId")==cid or bd.get("parentId")==cid or pid in ():
            pass
# need pad->parent mapping; print sample pad body keys
print("sample pad body:",json.dumps(pads[0][1],ensure_ascii=False)[:400])
