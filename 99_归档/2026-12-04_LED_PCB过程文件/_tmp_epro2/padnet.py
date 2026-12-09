import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
comp={}; pn={}
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    ty=hd.get("type")
    if ty=="COMPONENT" and "x" in bd and bd.get("x",0)>1000:
        comp[hd["id"]]=(bd["x"],bd["y"],bd.get("angle"))
    elif ty=="PAD_NET":
        key=json.loads(hd["id"])  # ["PAD_NET", compId, padNum, primId]
        pn[(key[1],key[2])]=bd["padNet"]
res=[]
for cid,(x,y,a) in comp.items():
    p1=pn.get((cid,"1")); p3=pn.get((cid,"3"))
    res.append((round(a),round(x),round(y),p1,p3))
for r in sorted(res,key=lambda r:(r[1],r[2])): print(r)
bad=[r for r in res if r[0]!=90 and not (r[3]=="V_COM" or r[4]=="V_COM" or (r[3] or "").endswith("_MID") or r[4] is None)]
print("--- V_COM on pad1:",[ (r[1],r[2]) for r in res if r[3]=="V_COM"])
print("--- V_COM on pad3:",[ (r[1],r[2]) for r in res if r[4]=="V_COM"])
