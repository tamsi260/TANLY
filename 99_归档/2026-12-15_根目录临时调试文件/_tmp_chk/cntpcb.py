import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
for f in [r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2", r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"]:
    cnt=collections.Counter(); cur=None
    for l in open(f,encoding="utf-8-sig"):
        t=l.strip()
        if '||' not in t: continue
        i=t.find('||')
        try: h=json.loads(t[:i])
        except Exception: continue
        ty=h.get('type')
        if ty=='DOCHEAD':
            b=t[i+2:].rstrip('|')
            try: cur=json.loads(b).get('uuid')
            except Exception: cur='?'
            continue
        if cur=='000e899bbf339f4e': cnt[ty]+=1
    print(f.split('\\')[-1], dict(sorted(cnt.items(), key=lambda kv:-kv[1])[:12]))
