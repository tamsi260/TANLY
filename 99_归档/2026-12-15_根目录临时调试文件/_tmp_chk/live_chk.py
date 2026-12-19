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
page=sch['81f817f4de4c638f']
# net labels + line groups
netlab=collections.defaultdict(list)
for t,h,bd in page['recs']:
    if t=='ATTR' and isinstance(bd,dict) and bd.get('key')=='NET':
        netlab[bd.get('parentId')].append((bd.get('value'),bd.get('x'),bd.get('y')))
multi={g:v for g,v in netlab.items() if len({x[0] for x in v})>1}
print("live sch: groups with multiple NET labels:",multi)
# check VREF_4 labels coordinates
print("VREF_4 labels:",[v for v in netlab.values() if any(x[0]=='VREF_4' for x in v)])
pcb=load(base+r"\pcb\PCB2.epcb2")
b=pcb['000e899bbf339f4e']
pn=[(h,bd) for t,h,bd in b['recs'] if t=='PAD_NET']
print("live pcb PAD_NET:",len(pn))
cnt=collections.Counter(bd.get('padNet') for h,bd in pn)
print("VREF_4 pads:",cnt.get('VREF_4'),"GND pads:",cnt.get('GND'))
for h,bd in pn:
    if bd.get('padNet')=='VREF_4': print("  VREF_4:",h.get('id'))
lines=[bd for t,h,bd in b['recs'] if t=='LINE' and isinstance(bd,dict) and 'netName' in bd]
print("live pcb lines:",len(lines),"vias:",sum(1 for t,h,bd in b['recs'] if t=='VIA'))
# count components
print("comps:",sum(1 for t,h,bd in b['recs'] if t=='COMPONENT'))
# find U4.12/RPD4.1/U5.12 nets via PAD_NET with comp designators
des={}; attr={}
for t,h,bd in b['recs']:
    if t=='ATTR' and isinstance(bd,dict):
        if bd.get('key')=='Designator': des[bd['parentId']]=bd.get('value')
        elif bd.get('key')=='Footprint': attr[bd['parentId']]=bd.get('value')
for h,bd in pn:
    hid=h.get('id')
    if isinstance(hid,str): hid=json.loads(hid)
    cid=hid[1]; num=hid[2]
    if (des.get(cid),str(num)) in (('U4','12'),('U5','12'),('RPD4','1'),('RPD4','2')):
        print("  pad",des.get(cid),num,"->",bd.get('padNet'))
