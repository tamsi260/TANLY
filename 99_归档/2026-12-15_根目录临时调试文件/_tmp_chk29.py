import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
pg="81f817f4de4c638f"; page=None
comp=[]
for l in open(p,encoding="utf-8-sig"):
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
    if h.get("type")=="DOCHEAD": page=(bd or {}).get("uuid"); continue
    if page==pg: comp.append((h,bd))
des={}
attrs={}
for h,bd in comp:
    if h.get("type")=="ATTR" and isinstance(bd,dict):
        pid=bd.get("parentId")
        attrs.setdefault(pid,{})[bd.get("key")]=bd.get("value")
        if bd.get("key")=="Designator": des[pid]=bd.get("value")
for h,bd in comp:
    if h.get("type")=="COMPONENT" and des.get(h.get("id")) in ("U5","U6"):
        a=attrs.get(h.get("id"),{})
        print(des[h.get("id")], h.get("id"), "partId",bd.get("partId"),"pos",bd.get("x"),bd.get("y"),"rot",bd.get("rotation"))
        for k in ("Symbol","Unit","Sub Part","Part","Designator","Name"):
            if k in a: print("   ",k,"=",a[k])
