import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
f=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2"
cur=None; rules=[]; rs=[]; meta=[]
for l in open(f,encoding="utf-8-sig"):
    t=l.strip()
    if '||' not in t: continue
    i=t.find('||')
    try: h=json.loads(t[:i]); b=t[i+2:].rstrip('|')
    except Exception: continue
    ty=h.get('type')
    if ty=='DOCHEAD':
        try: cur=json.loads(b).get('uuid')
        except Exception: cur='?'
        continue
    if cur!='000e899bbf339f4e': continue
    if ty in ('RULE','RULE_SELECTOR','LAYER_PHYS','POUR','POLY','CANVAS','META','ACTIVE_LAYER','LAYER'):
        try: bd=json.loads(b)
        except Exception: continue
        if ty=='RULE': rules.append(bd)
        elif ty=='RULE_SELECTOR': rs.append(bd)
        elif ty=='LAYER_PHYS': meta.append(bd)
        elif ty in ('POUR','POLY','CANVAS','META','ACTIVE_LAYER'): meta.append((ty,bd))
print("RULES:")
for r in rules: print("  ",json.dumps(r,ensure_ascii=False))
print("RULE_SELECTOR:",rs[:5])
print("LAYER_PHYS:",meta[:10] if False else [m for m in meta if not isinstance(m,tuple)])
for m in meta:
    if isinstance(m,tuple): print("  ",m[0], json.dumps(m[1],ensure_ascii=False)[:600])
