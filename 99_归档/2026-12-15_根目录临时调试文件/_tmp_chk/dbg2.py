import json,sys
sys.stdout.reconfigure(encoding="utf-8")
f=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2"
cur=None; n=0
for i,l in enumerate(open(f,encoding="utf-8-sig")):
    t=l.strip()
    if '||' not in t: continue
    j=t.find('||')
    try: h=json.loads(t[:j]); b=t[j+2:].rstrip('|')
    except Exception: continue
    ty=h.get('type')
    if ty=='DOCHEAD':
        cur=json.loads(b).get('uuid'); continue
    if cur=='000e899bbf339f4e' and ty=='LINE':
        try: json.loads(b)
        except Exception as e:
            print("line",i,"header",t[:j]); print("body head:",b[:300]); print("err:",e)
            n+=1
            if n>=2: break
