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
wires=collections.defaultdict(list); eps=[]
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        wires[bd["lineGroup"]].append((bd["startX"],bd["startY"],bd["endX"],bd["endY"]))
wire_net={}
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET":
        wire_net[bd.get("parentId")]=bd.get("value")
def tf(px,py,rot,conv):
    r=math.radians(rot); c,s=math.cos(r),math.sin(r)
    if conv=="A": return (px*c - py*s, px*s + py*c)
    return (px*c + py*s, -px*s + py*c)
def build(conv):
    pinpts=[]
    for cid,c in comps.items():
        if not c["sym"]: continue
        b=c["bd"]; cx,cy,rot=b["x"],b["y"],b.get("rotation",0)
        for pid,pd in sym_pins.get(c["sym"],{}).items():
            dx,dy=tf(pd[0],pd[1],rot,conv)
            pinpts.append((round(cx+dx,2),round(cy+dy,2),c["des"],pd[2],pd[3]))
    parent={}
    def find(a):
        while parent.setdefault(a,a)!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    # nodes: wire groups and pin points and junctions
    def key_of(pt): return ("P",pt)
    for g,segs in wires.items():
        gk=("W",g); find(gk)
        for i,(x1,y1,x2,y2) in enumerate(segs):
            a=(round(x1,2),round(y1,2)); b=(round(x2,2),round(y2,2))
            union(gk,key_of(a)); union(gk,key_of(b))
        # T-junction: any other node point lying on segment
    # collect all points: wire endpoints + pin points
    pts=set()
    for g,segs in wires.items():
        for x1,y1,x2,y2 in segs:
            pts.add((round(x1,2),round(y1,2))); pts.add((round(x2,2),round(y2,2)))
    for x,y,_,_,_ in pinpts: pts.add((x,y))
    def on_seg(px,py,x1,y1,x2,y2,tol=0.05):
        if abs((x2-x1)*(py-y1)-(y2-y1)*(px-x1))>tol*max(1,math.hypot(x2-x1,y2-y1)): return False
        if px<min(x1,x2)-tol or px>max(x1,x2)+tol: return False
        if py<min(y1,y2)-tol or py>max(y1,y2)+tol: return False
        return True
    for g,segs in wires.items():
        for x1,y1,x2,y2 in segs:
            for (px,py) in pts:
                if on_seg(px,py,x1,y1,x2,y2):
                    union(("W",g),key_of((px,py)))
    for x,y,des,num,name in pinpts:
        union(key_of((x,y)), key_of((x,y)))
    # assign pin nets
    res=collections.defaultdict(dict)
    for x,y,des,num,name in pinpts:
        root=find(key_of((x,y)))
        # gather wire nets in same root
        labels=set()
        res[des][num]=(root,name)
    # map roots to labels
    root_labels=collections.defaultdict(set)
    for g,segs in wires.items():
        r=find(("W",g))
        if g in wire_net: root_labels[r].add(wire_net[g])
    # merge same labels
    lab_root={}
    for r,ls in root_labels.items():
        for l in ls:
            if l in lab_root:
                # union roots (can't after? use find on parent) - do simple map
                pass
    return pinpts,parent,find,root_labels,wire_net,res
for conv in ("A","B"):
    pinpts,parent,find,root_labels,wire_net,res=build(conv)
    # count nets resolved
    byroot=collections.defaultdict(set)
    for r,ls in root_labels.items():
        for l in ls: byroot[find(r)].add(l)
    netof={}
    for x,y,des,num,name in pinpts:
        r=find(("P",(x,y)))
        # traverse? find on P node; wire root may differ unless unioned: wire unioned with (P,pt) nodes, so same root
        ls=byroot.get(r,set())
        netof[(des,num)]=ls
    print("== conv",conv,"pins with net:",sum(1 for v in netof.values() if v),"/",len(netof),"multi-label roots:",sum(1 for v in netof.values() if len(v)>1))
    for k in [("U4","12"),("U4","13"),("U5","12"),("RPD4","1"),("RPD4","2"),("U4","16"),("U4","3"),("U4","11"),("U4","6")]:
        print(k, netof.get(k))
