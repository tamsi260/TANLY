import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
base=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3"
def load(f):
    docs={}; cur=None
    for l in open(f,encoding="utf-8-sig"):
        t=l.strip()
        if '||' not in t: continue
        i=t.find('||')
        try: h=json.loads(t[:i]); b=t[i+2:]
        except Exception: continue
        while b and b[-1] in '|': b=b[:-1]
        try: bd=json.loads(b) if b else None
        except Exception: bd=None
        if h.get('type')=='DOCHEAD': cur=bd.get('uuid'); docs[cur]={'head':bd,'recs':[]}; continue
        if cur is not None: docs[cur]['recs'].append((h.get('type'),h,bd))
    return docs
sch=load(base+r"\sch\Schematic3\P1.esch2")
# find component ids for RPD4 (and its Value attr), U4, U5
des={}
for t,h,bd in sch['81f817f4de4c638f']['recs']:
    if t=='ATTR' and isinstance(bd,dict) and bd.get('key')=='Designator':
        des.setdefault(bd.get('parentId'),[]).append(bd.get('value'))
for t,h,bd in sch['81f817f4de4c638f']['recs']:
    if t=='ATTR' and isinstance(bd,dict) and bd.get('parentId') in [k for k,v in des.items() if 'RPD4' in v]:
        print("RPD4 attr:",bd.get('key'),bd.get('value'))
# also U4/U5 part numbers via ATTR
for t,h,bd in sch['81f817f4de4c638f']['recs']:
    if t=='ATTR' and isinstance(bd,dict) and bd.get('parentId') in [k for k,v in des.items() if v and v[0] in ('U4','U5')]:
        if bd.get('key') in ('Name','Value','Manufacturer Part','LCSC Part'):
            print(v[0] if (v:=des.get(bd['parentId'])) else '?',bd.get('key'),bd.get('value'))
