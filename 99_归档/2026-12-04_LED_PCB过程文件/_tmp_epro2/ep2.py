import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
def d2seg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
rows=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="LINE": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if "netName" not in bd: continue
    rows.append((hd["id"],bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]))
for label,pt in [("CH4_N via",(2346,1898))]:
    print("near",pt)
    for s in rows:
        d=d2seg(pt[0],pt[1],s[3],s[4],s[5],s[6])
        if d<20 and s[2]==2:
            print(f"   {d:5.1f} {s[0]} {s[1]} L{s[2]} {s[3:7]} w{s[7]}")
