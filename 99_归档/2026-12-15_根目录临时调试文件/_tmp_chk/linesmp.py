import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
f=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2"
cur=None; samples=[]; keys=collections.Counter(); vias=[]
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
    if ty=='LINE':
        try: bd=json.loads(b)
        except Exception: bd=None
        if isinstance(bd,dict):
            keys[tuple(sorted(bd.keys()))]+=1
            if len(samples)<3: samples.append(bd)
    if ty=='VIA':
        try: bd=json.loads(b)
        except Exception: bd=None
        if isinstance(bd,dict) and len(vias)<3: vias.append(bd)
for k,v in keys.most_common(6): print(v,k)
print("sample lines:"); [print("  ",s) for s in samples]
print("sample vias:"); [print("  ",s) for s in vias]
