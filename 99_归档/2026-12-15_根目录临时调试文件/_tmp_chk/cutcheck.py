import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=[q for q in G["pads"] if q["layer"] in (1,2)]; lines=G["lines"]; vias=G["vias"]
def seg_dist(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-x1,py-y1)
    t=max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx),py-(y1+t*dy))
def pad_dist(px,py,q):
    r=math.radians(-q["ang"]); c,s=math.cos(r),math.sin(r)
    dx,dy=px-q["x"],py-q["y"]; lx=dx*c-dy*s; ly=dx*s+dy*c
    ex=max(0,abs(lx)-q["w"]/2); ey=max(0,abs(ly)-q["h"]/2)
    return math.hypot(ex,ey)
cuts=[("A U5.12-11 gap",2877.2,2770.2),("B U5.12 up",2857.2,2815.0),("C U4.12 horiz",2450.0,2130.0),("D RPD4.1 up",2600.6,2100.0)]
for name,x,y in cuts:
    best=(1e9,None)
    for l in lines:
        if l["layerId"]!=1: continue
        d=seg_dist(x,y,l["startX"],l["startY"],l["endX"],l["endY"])
        if d<best[0]: best=(d,("line",l["netName"],round(l['startX'],1),round(l['startY'],1),round(l['endX'],1),round(l['endY'],1),l["width"]))
    for q in pads:
        if q["layer"]!=1: continue
        d=pad_dist(x,y,q)
        if d<best[0]: best=(d,("pad",q["des"],q["num"],q["net"]))
    for v in vias:
        d=math.hypot(x-v["centerX"],y-v["centerY"])-v["viaDiameter"]/2
        if d<best[0]: best=(d,("via",v["netName"],round(v['centerX'],1),round(v['centerY'],1),v["viaDiameter"]))
    print(f"{name} ({x},{y}): nearest copper {best[0]:.1f} mil -> {best[1]}")
print()
# RPD4 value from schematic: look at ATTR VALUE on RPD4 / BOM
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
comp=None; vals={}; des={}
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if "||" not in t: continue
    i=t.find("||"); h=t[:i]; b=t[i+2:].rstrip("|")
    try: hd=json.loads(h); bd=json.loads(b)
    except Exception: continue
    if hd.get("type")=="ATTR" and isinstance(bd,dict):
        pid=bd.get("parentId")
        if bd.get("key")=="Designator": des[pid]=bd.get("value")
        elif bd.get("key") in ("Value","value","Comment","Name"): vals.setdefault(pid,{})[bd.get("key")]=bd.get("value")
for pid,n in des.items():
    if n in ("RPD4","RPD3","RPD5","U4","U5","R4","R5","RS4"):
        print(n, vals.get(pid))
