import json,sys,zipfile,os
sys.stdout.reconfigure(encoding="utf-8")
def parse(path):
    docs={}; cur=None; recs=[]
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
        if h.get("type")=="DOCHEAD":
            cur=(bd or {}).get("uuid"); docs[cur]={"type":(bd or {}).get("docType"),"recs":[]}; continue
        if cur: docs[cur]["recs"].append((h,bd))
    return docs
for fn,tag in [(r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru","-3project"),(r"E:\比赛\挑战杯\_tmp_chk\LED驱动板.epru","LED驱动板.epro2")]:
    print("#"*20,tag)
    d=parse(fn)
    pcbs=[u for u,v in d.items() if v["type"]=="PCB"]
    print("pcbs",pcbs)
    for u in pcbs:
        recs=d[u]["recs"]
        comps=[bd for h,bd in recs if h.get("type")=="COMPONENT"]
        pads=[bd for h,bd in recs if h.get("type")=="PAD_NET"]
        print(" PCB",u,"comps",len(comps),"padnets",len(pads))
        if len(comps)<20:
            # light board
            pn={}
            for h,bd in recs:
                if h.get("type")=="PAD_NET":
                    hid=h.get("id"); cid=hid[1]; num=hid[2]
                    pn[(cid,num)]=bd.get("padNet")
            for c,bd in [(None,c) for c in comps]:
                nm="?"
                try:
                    dn=json.loads(bd["attrs"].get("DeviceName","{}")).get("name")
                except Exception: dn="?"
                des=bd["attrs"].get("Designator") or bd["attrs"].get("designator") or ""
                cid=(h, )
                print("  ",des,dn,"angle",bd.get("angle"),"pos",bd.get("x"),bd.get("y"))
        # lines/vias
        lines=[bd for h,bd in recs if h.get("type")=="LINE"]
        vias=[bd for h,bd in recs if h.get("type")=="VIA"]
        print("  lines",len(lines),"vias",len(vias))
        # check for short signature
        sig=[L for L in lines if abs(L.get("startX",0)-2390)<0.01 and abs(L.get("startY",0)-1778.5)<0.01]
        sig2=[V for V in vias if abs(V.get("centerX",0)-2389.64)<0.5 and abs(V.get("centerY",0)-1948.7)<0.5]
        print("  short-track(2390,1778.5):",len(sig),"short-via(2389.64,1948.7):",len(sig2))
