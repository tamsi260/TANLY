import json,sys
sys.stdout.reconfigure(encoding="utf-8")
def parse(path):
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
        if h.get("type")=="DOCHEAD":
            cur=(bd or {}).get("uuid"); docs[cur]={"type":(bd or {}).get("docType"),"recs":[]}; continue
        if cur: docs[cur]["recs"].append((h,bd))
    return docs
d=parse(r"E:\比赛\挑战杯\_tmp_chk\fixed_2026-12-04.epru")
print("docs",[(u,v["type"],len(v["recs"])) for u,v in d.items()])
for u,v in d.items():
    if v["type"]!="PCB": continue
    recs=v["recs"]
    comps=[(h,bd) for h,bd in recs if h.get("type")=="COMPONENT"]
    pn={}
    for h,bd in recs:
        if h.get("type")=="PAD_NET":
            hid=h.get("id"); pn[(hid[1],hid[2])]=bd.get("padNet")
    print("PCB",u,"comps",len(comps))
    lines=[bd for h,bd in recs if h.get("type")=="LINE"]; vias=[bd for h,bd in recs if h.get("type")=="VIA"]
    print(" lines",len(lines),"vias",len(vias))
    for h,bd in comps:
        dn="?"
        try: dn=json.loads(bd["attrs"].get("DeviceName","{}")).get("name")
        except Exception: pass
        des=""; 
        print("  ",des,dn,bd.get("angle"),bd.get("x"),bd.get("y"),pn.get((h.get("id"),"1")),pn.get((h.get("id"),"3")))
