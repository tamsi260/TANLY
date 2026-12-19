import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
# reuse simple approach: build sections
page=None; secs=collections.defaultdict(list); doctypes={}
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
    if h.get("type")=="DOCHEAD":
        page=(bd or {}).get("uuid"); doctypes[page]=(bd or {}).get("docType"); continue
    secs[page].append((h,bd))
# symbols
sym_pins=collections.defaultdict(dict)
for pg,rs in secs.items():
    if doctypes.get(pg)!="SYMBOL": continue
    for h,bd in rs:
        if h.get("type")=="PIN":
            sym_pins[pg][h.get("id")]=[bd.get("x"),bd.get("y"),None,None]
    for h,bd in rs:
        if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key") in ("Pin Number","Pin Name"):
            pid=bd.get("parentId")
            if pid in sym_pins[pg]:
                if bd["key"]=="Pin Number": sym_pins[pg][pid][2]=bd.get("value")
                else: sym_pins[pg][pid][3]=bd.get("value")
pg="81f817f4de4c638f"
comps={}
for h,bd in secs[pg]:
    if h.get("type")=="COMPONENT":
        comps[h.get("id")]={"bd":bd,"sym":None,"des":None}
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("parentId") in comps:
        if bd.get("key")=="Symbol": comps[bd["parentId"]]["sym"]=bd.get("value")
        if bd.get("key")=="Designator": comps[bd["parentId"]]["des"]=bd.get("value")
eps=set()
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        eps.add((round(bd["startX"],2),round(bd["startY"],2))); eps.add((round(bd["endX"],2),round(bd["endY"],2)))
def tf(px,py,rot,conv):
    r=math.radians(rot); c,s=math.cos(r),math.sin(r)
    if conv=="A": return (px*c - py*s, px*s + py*c)
    return (px*c + py*s, -px*s + py*c)
for conv in ("A","B"):
    stat=collections.Counter(); tot=collections.Counter()
    for cid,c in comps.items():
        if not c["sym"]: continue
        b=c["bd"]; cx,cy,rot=b["x"],b["y"],b.get("rotation",0)
        for pid,pd in sym_pins.get(c["sym"],{}).items():
            dx,dy=tf(pd[0],pd[1],rot,conv)
            x,y=round(cx+dx,2),round(cy+dy,2)
            tot[rot]+=1
            if (x,y) in eps: stat[rot]+=1
    print(conv,{k:(stat[k],tot[k]) for k in tot})
