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
wires=collections.defaultdict(list)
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
# print all U5 entries
ent=[c for c in comps.values() if c["des"]=="U5"]
for c in ent:
    b=c["bd"]; print("U5 comp", c["sym"], "pos",b["x"],b["y"],"rot",b.get("rotation"),"sympins",len(sym_pins.get(c["sym"],{})))
    for pid,pd in sym_pins.get(c["sym"],{}).items(): print("   pin",pd[2],pd[3],pd[0],pd[1])
# wires near VREF_4 label coordinates: 890,-160 -> wire?
for g in wire_net:
    pass
print("VREF_4 wires:",[g for g,n in wire_net.items() if n=="VREF_4"])
for g in [g for g,n in wire_net.items() if n=="VREF_4"]:
    print(" ",g,wires[g])
print("wires near (960,-190):")
for g,segs in wires.items():
    for x1,y1,x2,y2 in segs:
        if min(abs(x1-960),abs(x2-960))<60 and min(abs(y1+190),abs(y2+190))<60:
            print("  ",g,wire_net.get(g),(x1,y1,x2,y2))
