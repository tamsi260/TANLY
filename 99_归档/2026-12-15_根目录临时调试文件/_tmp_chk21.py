import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; recs=[]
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
        page=(bd or {}).get("uuid"); continue
    recs.append((page,h,bd))
# symbol pins: symbol uuid -> {pinid: (x,y,num,name)}
sym_pins=collections.defaultdict(dict)
# gather symbol sections: page is uuid of doc; find DOCHEAD type SYMBOL
symdocs={}
for page,h,bd in recs:
    pass
# need doc types
doctypes={}
page=None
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
        page=(bd or {}).get("uuid"); doctypes[page]=(bd or {}).get("docType")
for page,h,bd in recs:
    if doctypes.get(page)=="SYMBOL" and h.get("type")=="PIN":
        sym_pins[page][h.get("id")]=[bd.get("x"),bd.get("y"),bd.get("rotation"),bd.get("length"),None,None]
pinnum={}
for page,h,bd in recs:
    if doctypes.get(page)=="SYMBOL" and h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key") in ("Pin Number","Pin Name"):
        pid=bd.get("parentId")
        if pid in sym_pins.get(page,{}):
            if bd["key"]=="Pin Number": sym_pins[page][pid][4]=bd.get("value")
            else: sym_pins[page][pid][5]=bd.get("value")
# placed components on page 81f817f4de4c638f
pg="81f817f4de4c638f"
comps={}
for page,h,bd in recs:
    if page==pg and h.get("type")=="COMPONENT":
        comps[h.get("id")]={"bd":bd,"sym":None,"des":None}
for page,h,bd in recs:
    if page==pg and h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("parentId") in comps:
        if bd.get("key")=="Symbol": comps[bd["parentId"]]["sym"]=bd.get("value")
        if bd.get("key")=="Designator": comps[bd["parentId"]]["des"]=bd.get("value")
# wire lines
lines=[]
for page,h,bd in recs:
    if page==pg and h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        lines.append((bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["lineGroup"]))
# net labels attached to wires (parentId = wire id)
wire_net={}
for page,h,bd in recs:
    if page==pg and h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET":
        wire_net[bd.get("parentId")]=bd.get("value")
print("wires",len(wire_net),"lines",len(lines))
# test transforms: pin endpoints must touch a line endpoint
def tf(px,py,rot,mirror,conv):
    if mirror: px=-px
    r=math.radians(rot)
    c,s=math.cos(r),math.sin(r)
    if conv=="A": return (px*c - py*s, px*s + py*c)
    return (px*c + py*s, -px*s + py*c)
endpoints=set()
for x1,y1,x2,y2,g in lines:
    endpoints.add((round(x1,2),round(y1,2))); endpoints.add((round(x2,2),round(y2,2)))
for conv in ("A","B"):
    hit=tot=0
    for cid,c in comps.items():
        if not c["sym"]: continue
        pins=sym_pins.get(c["sym"],{})
        b=c["bd"]; cx,cy,rot=b["x"],b["y"],b.get("rotation",0); mir=b.get("isMirror",False)
        for pid,pd in pins.items():
            dx,dy=tf(pd[0],pd[1],rot,mir,conv)
            x,y=cx+dx,cy+dy
            tot+=1
            if (round(x,2),round(y,2)) in endpoints: hit+=1
    print(conv,"pin hits",hit,"/",tot)
