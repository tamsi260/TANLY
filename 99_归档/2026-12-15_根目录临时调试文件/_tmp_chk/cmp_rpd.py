import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
for f in [r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru", r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\sch\Schematic3\P1.esch2"]:
    des={}; attrs=collections.defaultdict(dict)
    for l in open(f,encoding="utf-8-sig"):
        t=l.strip()
        if '||' not in t: continue
        i=t.find('||')
        try: h=json.loads(t[:i]); b=t[i+2:].rstrip('|')
        except Exception: continue
        if h.get('type')!='ATTR': continue
        try: bd=json.loads(b)
        except Exception: continue
        if not isinstance(bd,dict): continue
        pid=bd.get('parentId')
        if bd.get('key')=='Designator': des[pid]=bd.get('value')
        attrs[pid][bd.get('key')]=bd.get('value')
    print("=====",f.split('\\')[-1])
    for pid,d in sorted(des.items(), key=lambda kv: str(kv[1])):
        if d in ('RPD4','R3'):
            print("  ",d,"| MPN:",attrs[pid].get('Manufacturer Part'),"| FP:",attrs[pid].get('Supplier Footprint'),"| SPN:",attrs[pid].get('Supplier Part'))
    # vias non-empty in exported epru control pcb?
