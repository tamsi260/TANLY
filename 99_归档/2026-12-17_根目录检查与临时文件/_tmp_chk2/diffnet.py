import json,sys,collections,os
sys.stdout.reconfigure(encoding="utf-8")
def load(path):
    docs={}; cur=None
    for l in open(path,encoding="utf-8-sig"):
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
    return docs
def pcbnet(docs):
    # find control PCB: the one with >50 comps
    best=None
    fps={u:d for u,d in docs.items() if d["head"].get("docType")=="FOOTPRINT"}
    fpp={u:{h.get("id"):bd for t,h,bd in d["recs"] if t=="PAD" and isinstance(bd,dict)} for u,d in fps.items()}
    for u,d in docs.items():
        if d["head"].get("docType")!="PCB": continue
        comps={h.get("id"):bd for t,h,bd in d["recs"] if t=="COMPONENT"}
        if len(comps)>50: best=u
    recs=docs[best]["recs"]
    comps={}; desig={}; fpof={}
    for t,h,bd in recs:
        if t=="COMPONENT": comps[h.get("id")]=bd
        elif t=="ATTR" and isinstance(bd,dict):
            if bd.get("key")=="Designator": desig[bd["parentId"]]=bd.get("value")
            elif bd.get("key")=="Footprint": fpof[bd["parentId"]]=bd.get("value")
    padnet={}
    for t,h,bd in recs:
        if t=="PAD_NET":
            hid=h.get("id")
            if isinstance(hid,str): hid=json.loads(hid)
            padnet[(hid[1],hid[2],hid[3])]=bd.get("padNet")
    pin2net={}
    for cid,c in comps.items():
        fp=fpof.get(cid)
        if fp not in fpp: continue
        d=desig.get(cid,"?")
        for pid,bd in fpp[fp].items():
            n=bd.get("num")
            pin2net[f"{d}.{n}"]=(padnet.get((cid,n,pid),"") or "")
    return pin2net
oldp=r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\LED驱动板-3.epru"
if not os.path.exists(oldp):
    # find old epru
    import glob
    c=glob.glob(r"E:\比赛\挑战杯\99_归档\**\LED驱动板-3.epru",recursive=True)
    print("cands",c); oldp=c[0]
A=pcbnet(load(oldp)); B=pcbnet(load(r"E:\比赛\挑战杯\_tmp_chk2\LED驱动板-3_.epru"))
print("old pins",len(A),"new pins",len(B))
ka,kb=set(A),set(B)
print("only old:",sorted(ka-kb)[:20]); print("only new:",sorted(kb-ka)[:20])
diffs=[(k,A.get(k),B.get(k)) for k in sorted(ka&kb) if (A.get(k) or "")!=(B.get(k) or "")]
print("net diffs:",len(diffs))
for k,a,b in diffs: print(f"  {k}: {a!r} -> {b!r}")
