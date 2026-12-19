import json,sys,collections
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
D=load("LED驱动板-3_.epru")
# ---- C13 nets from PCB ----
def pcb_info(doc):
    recs=D[doc]["recs"]
    attr=collections.defaultdict(dict)
    for t,h,bd in recs:
        if t=="ATTR" and isinstance(bd,dict): attr[bd.get("parentId")][bd.get("key")]=bd.get("value")
    pn={}
    for t,h,bd in recs:
        if t=="PAD_NET":
            hid=h.get("id")
            if isinstance(hid,str): hid=json.loads(hid)
            pn[(hid[1],hid[2],hid[3])]=bd.get("padNet")
    fps={}
    for t,h,bd in D[doc]["recs"]: pass
    return attr,pn
ctrl=[u for u,d in D.items() if d["head"].get("docType")=="PCB" and sum(1 for t,h,bd in d["recs"] if t=="COMPONENT")>50][0]
attr,pn=pcb_info(ctrl)
# component -> footprint; footprint pad defs
fpof={cid: a.get("Footprint") for cid,a in attr.items()}
# find footprint docs
fppads={}
for u,d in D.items():
    if d["head"].get("docType")=="FOOTPRINT":
        pads={}
        for t,h,bd in d["recs"]:
            if t=="PAD" and isinstance(bd,dict): pads[bd.get("num")]=bd
        fppads[u]=pads
for cid,a in attr.items():
    if a.get("Designator")=="C13":
        fp=fpof[cid]; print("C13 fp",fp,"at",[ (bd.get("x"),bd.get("y")) for t,h,bd in D[ctrl]["recs"] if t=="COMPONENT" and h.get("id")==cid])
        for num in (fppads.get(fp,{}) or {}):
            print("  pad",num,"->",pn.get((cid,num,None)) or [v for k,v in pn.items() if k[0]==cid][:0])
        print("  all padnets for C13:",[(k[1],v) for k,v in pn.items() if k[0]==cid])
# ---- schematic page check ----
page=ctrl and "81f817f4de4c638f"
recs=D[page]["recs"]
lines={}; labels=collections.defaultdict(list); comps={}; pins={}; attrs=collections.defaultdict(dict)
for t,h,bd in recs:
    if t=="LINE" and isinstance(bd,dict) and bd.get("lineGroup"): lines[bd["lineGroup"]]=bd
    elif t=="ATTR" and isinstance(bd,dict):
        attrs[bd.get("parentId")][bd.get("key")]=bd.get("value")
        if bd.get("key")=="NET" and bd.get("value"): labels[bd.get("parentId")].append((bd.get("value"),bd.get("x"),bd.get("y")))
    elif t=="COMPONENT": comps[h.get("id")]=bd
    elif t=="PIN": pins[h.get("id")]=bd
print("== schematic wire groups with >1 distinct NET label:")
for g,ls in labels.items():
    vals={v for v,_,_ in ls}
    if len(vals)>1:
        L=lines.get(g)
        print("  group",g,vals, [(v,x,y) for v,x,y in ls], "line",L and (L.get("startX"),L.get("startY"),L.get("endX"),L.get("endY")))
print("== labels on non-line parents (pins?) count:",sum(1 for g in labels if g not in lines))
# labels whose parent is a LINE group exist; list labels count
print("total label groups:",len(labels))
