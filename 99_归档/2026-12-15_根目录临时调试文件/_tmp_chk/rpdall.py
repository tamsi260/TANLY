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
sch=load(base+r"\sch\Schematic3\P1.esch2")['81f817f4de4c638f']['recs']
des={}; attrs=collections.defaultdict(dict)
for t,h,bd in sch:
    if t=='ATTR' and isinstance(bd,dict):
        pid=bd.get('parentId')
        if bd.get('key')=='Designator': des[pid]=bd.get('value')
        attrs[pid][bd.get('key')]=bd.get('value')
# one designator per comp id (schematic COMPONENT recs have same id?)
for pid,d in sorted(des.items(), key=lambda kv: kv[1]):
    if d.startswith('RPD') or d=='R3':
        a=attrs[pid]
        print(d, "| MPN:",a.get('Manufacturer Part'),"| Footprint:",a.get('Supplier Footprint'),"| SupplierPart:",a.get('Supplier Part'),"| Value:",a.get('Value') or a.get('Description'))
