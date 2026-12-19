import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
docs={}; cur=None
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
    if cur: docs[cur]["recs"].append((h.get("type"),h,bd))
CB="000e899bbf339f4e"
recs=docs[CB]["recs"]
fps={u:d for u,d in docs.items() if d["head"].get("docType")=="FOOTPRINT"}
fppads={u:{h.get("id"):(h,bd) for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)} for u,d in fps.items()}
comps={}; order=[]
padnet={}
for t,h,bd in recs:
    if t=="COMPONENT": comps[h.get("id")]=bd; order.append(h.get("id"))
    elif t=="PAD_NET":
        hid=h.get("id")
        if isinstance(hid,str):
            try: hid=json.loads(hid)
            except Exception: hid=[hid]
        padnet.setdefault(hid[1],{})[(bd.get("padNum") if bd.get("padNum") is not None else None)]=bd.get("padNet")
def cname(cid):
    for k in ("Designator","Designator1"):
        try:
            v=json.loads(comps[cid].get("attrs",{}).get(k,""))
            if isinstance(v,dict) and v.get("name"): return v["name"]
        except Exception: pass
    try:
        dn=json.loads(comps[cid].get("attrs",{}).get("DeviceName","{}")).get("name","?")
    except Exception: dn="?"
    return dn
def comp_fp(cid):
    prims=set()
    for t,h,bd in recs:
        if t=="PAD_NET":
            hid=h.get("id")
            if isinstance(hid,str):
                try: hid=json.loads(hid)
                except Exception: continue
            if hid[1]==cid: prims.add(hid[2])
    cand=[u for u,pm in fppads.items() if prims and prims<=set(pm.keys())]
    return cand[0] if cand else None
def rot(x,y,a):
    r=math.radians(a); c,s=math.cos(r),math.sin(r); return (x*c-y*s, x*s+y*c)
# print key comps
for cid in order:
    nm=cname(cid); c=comps[cid]
    if nm in ("U4","U5","U6","RPD4","R3","U3"):
        print("COMP",nm,cid,"pos",(c["x"],c["y"]),"ang",c.get("angle"),"fp",comp_fp(cid))
# dump pad nets for U4,U5,RPD4
for cid in order:
    nm=cname(cid); c=comps[cid]
    if nm not in ("U4","U5","RPD4"): continue
    fp=comp_fp(cid)
    for pid,(h,bd) in fppads[fp].items():
        if bd.get("num") in ("12","13","14","1","2") or nm=="U4":
            net=None
            for t,h2,bd2 in recs:
                if t=="PAD_NET":
                    hid=h2.get("id")
                    if isinstance(hid,str):
                        try: hid=json.loads(hid)
                        except Exception: continue
                    if hid[1]==cid and hid[2]==pid: net=bd2.get("padNet")
            lx,ly=bd.get("centerX",0),bd.get("centerY",0); wx,wy=rot(lx,ly,c.get("angle",0))
            print(f"  {nm} pad{bd.get('num')} prim {pid} local({lx},{ly}) -> world({c['x']+wx:.2f},{c['y']+wy:.2f}) net={net}")
