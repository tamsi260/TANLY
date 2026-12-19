import json,sys,math,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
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
sym_pins=collections.defaultdict(dict)
for pg,rs in secs.items():
    if doctypes.get(pg)!="SYMBOL": continue
    for h,bd in rs:
        if h.get("type")=="PIN":
            sym_pins[pg][h.get("id")]=[bd.get("x"),bd.get("y"),None,None,bd.get("partId")]
    for h,bd in rs:
        if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key") in ("Pin Number","Pin Name"):
            pid=bd.get("parentId")
            if pid in sym_pins[pg]:
                if bd["key"]=="Pin Number": sym_pins[pg][pid][2]=bd.get("value")
                else: sym_pins[pg][pid][3]=bd.get("value")
pg="81f817f4de4c638f"
comps={}
for h,bd in secs[pg]:
    if h.get("type")=="COMPONENT": comps[h.get("id")]={"bd":bd,"sym":None,"des":None}
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("parentId") in comps:
        if bd.get("key")=="Symbol": comps[bd["parentId"]]["sym"]=bd.get("value")
        if bd.get("key")=="Designator": comps[bd["parentId"]]["des"]=bd.get("value")
wires=collections.defaultdict(list)
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        wires[bd["lineGroup"]].append((bd["startX"],bd["startY"],bd["endX"],bd["endY"]))
wire_net={}
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET": wire_net[bd.get("parentId")]=bd.get("value")
def tf(px,py,rot,conv):
    r=math.radians(rot); c,s=math.cos(r),math.sin(r)
    if conv=="A": return (px*c - py*s, px*s + py*c)
    return (px*c + py*s, -px*s + py*c)
def trace(conv):
    parent={}
    def find(a):
        while parent.setdefault(a,a)!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    pts=set()
    for g,segs in wires.items():
        find(("W",g))
        for x1,y1,x2,y2 in segs:
            a=(round(x1,2),round(y1,2)); b=(round(x2,2),round(y2,2)); pts.add(a); pts.add(b)
            union(("W",g),("P",a)); union(("W",g),("P",b))
    pinpts=[]
    for cid,c in comps.items():
        if not c["sym"]: continue
        b=c["bd"]; cx,cy,rot=b["x"],b["y"],b.get("rotation",0)
        for pid,pd in sym_pins.get(c["sym"],{}).items():
            if pd[4] and b.get("partId") and pd[4]!=b.get("partId"): continue
            dx,dy=tf(pd[0],pd[1],rot,conv); pt=(round(cx+dx,2),round(cy+dy,2)); pts.add(pt)
            pinpts.append((pt,c["des"],pd[2]))
    def on_seg(px,py,x1,y1,x2,y2):
        if abs((x2-x1)*(py-y1)-(y2-y1)*(px-x1))>0.1*max(1,math.hypot(x2-x1,y2-y1)): return False
        return min(x1,x2)-0.05<=px<=max(x1,x2)+0.05 and min(y1,y2)-0.05<=py<=max(y1,y2)+0.05
    for g,segs in wires.items():
        for x1,y1,x2,y2 in segs:
            for pt in pts:
                if on_seg(pt[0],pt[1],x1,y1,x2,y2): union(("W",g),("P",pt))
    root_lab=collections.defaultdict(set)
    for g,n in wire_net.items(): root_lab[find(("W",g))].add(n)
    out={}
    for pt,des,num in pinpts:
        labs=root_lab.get(find(("P",pt)),set())
        out[(des,num)]=labs
    return out
# PCB netlist
pr="000e899bbf339f4e"
pdes={}
for h,bd in secs[pr]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="Designator": pdes[bd.get("parentId")]=bd.get("value")
pn=collections.defaultdict(dict)
for h,bd in secs[pr]:
    if h.get("type")=="PAD_NET":
        arr=json.loads(h.get("id")); des=pdes.get(arr[1])
        if des: pn[des][arr[2]]=bd.get("padNet")
for conv in ("A","B"):
    r=trace(conv); agree=dis=0; ex=[]
    for (des,num),labs in r.items():
        if des not in pn or num not in pn.get(des,{}): continue
        a=pn[des][num]
        if not labs: continue
        if labs=={a}: agree+=1
        else:
            dis+=1
            if len(ex)<12: ex.append((des,num,sorted(labs),a))
    print(conv,"agree",agree,"disagree",dis)
    print("   dis examples",ex)
r=trace("B")
for des in ("U4","U5","U6","RPD4","RPD1"):
    if any(k[0]==des for k in r):
        print(des, {num:sorted(labs) for (d,num),labs in sorted(r.items(), key=lambda kv:(str(kv[0][1]))) if d==des})
