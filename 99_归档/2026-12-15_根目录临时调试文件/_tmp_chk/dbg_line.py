import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
f=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2"
cur=None; seg=0; heads=[]; bad=collections.Counter(); samples=[]
for l in open(f,encoding="utf-8-sig"):
    t=l.strip()
    if '||' not in t: continue
    i=t.find('||')
    try: h=json.loads(t[:i]); b=t[i+2:].rstrip('|')
    except Exception: continue
    ty=h.get('type')
    if ty=='DOCHEAD':
        d=json.loads(b); heads.append((d.get('docType'),d.get('uuid'))); cur=d.get('uuid'); seg+=1; continue
    if cur=='000e899bbf339f4e' and ty=='LINE':
        try: bd=json.loads(b)
        except Exception: bad['parse']+=1; continue
        if not isinstance(bd,dict):
            bad[type(bd).__name__]+=1
            if len(samples)<3: samples.append(str(b)[:160])
print("DOCHEADs:",len(heads), heads[-3:])
print("bad:",bad); print(samples)
# how many entries have cur==uuid
