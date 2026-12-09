import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
objs=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if hd.get("type")=="LINE" and "netName" in bd:
        objs.append(dict(k="T",net=bd["netName"],lay=bd["layerId"],x1=bd["startX"],y1=bd["startY"],x2=bd["endX"],y2=bd["endY"],r=bd["width"]/2.0))
    elif hd.get("type")=="VIA":
        objs.append(dict(k="V",net=bd["netName"],lay=0,x=bd["centerX"],y=bd["centerY"],r=bd["viaDiameter"]/2.0))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]
        objs.append(dict(k="P",net=p["net"],lay=p["layer"],x=p["x"],y=p["y"],r=max(sh[1],sh[2])/2.0,tag=c["des"]+"."+p["num"]))
for p in D["standalonePads"]:
    if p.get("metal"): objs.append(dict(k="P",net=p["net"],lay=p["layer"],x=p["x"],y=p["y"],r=max(p["shape"][1],p["shape"][2])/2.0,tag=p["num"]))
n=len(objs); par=list(range(n))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def u(a,b):
    ra,rb=f(a),f(b)
    if ra!=rb: par[ra]=rb
def d2o(a,b):
    ax=min(a["x1"],a["x2"]); bx=max(a["x1"],a["x2"])
    ay=min(a["y1"],a["y2"]); by=max(a["y1"],a["y2"])
    dx=max(0, max(ax-b["x"], b["x"]-bx)); dy=max(0, max(ay-b["y"], b["y"]-by))
    if a["k"]=="V":
        dx=max(0, max(min(a["x1"],a["x2"])-b["x"], b["x"]-max(a["x1"],a["x2"])))
        return math.hypot(a["x1"]-b["x"],a["y1"]-b["y"])
    return math.hypot(dx,dy)
def touch(a,b,TOL=2.0):
    if a["net"]!=b["net"]: return False
    if a["k"]!="V" and b["k"]!="V" and a["lay"]!=b["lay"]: return False
    ka,kb=a["k"],b["k"]
    if ka=="T" and kb=="T": d=segseg(a,b)
    elif ka=="T" and kb in ("V","P"): d=ptseg(b["x"],b["y"],a)
    elif kb=="T" and ka in ("V","P"): d=ptseg(a["x"],a["y"],b)
    else: d=math.hypot(a["x"]-b["x"],a["y"]-b["y"])
    return d <= a["r"]+b["r"]+TOL
def ptseg(px,py,a):
    dx,dy=a["x2"]-a["x1"],a["y2"]-a["y1"]; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-a["x1"])*dx+(py-a["y1"])*dy)/L2))
    return math.hypot(px-(a["x1"]+t*dx),py-(a["y1"]+t*dy))
def segseg(a,b):
    best=min(ptseg(a["x1"],a["y1"],b),ptseg(a["x2"],a["y2"],b),ptseg(b["x1"],b["y1"],a),ptseg(b["x2"],b["y2"],a))
    for k in range(1,20):
        t=k/20.0
        best=min(best,ptseg(a["x1"]+(a["x2"]-a["x1"])*t,a["y1"]+(a["y2"]-a["y1"])*t,b))
    for k in range(1,20):
        t=k/20.0
        best=min(best,ptseg(b["x1"]+(b["x2"]-b["x1"])*t,b["y1"]+(b["y2"]-b["y1"])*t,a))
    return best
# 网格加速
G={}
for i,o in enumerate(objs):
    xs=[o["x1"],o["x2"]] if o["k"]=="T" else [o["x"]]
    ys=[o["y1"],o["y2"]] if o["k"]=="T" else [o["y"]]
    for gx in range(int((min(xs)-20)//50), int((max(xs)+20)//50)+1):
        for gy in range(int((min(ys)-20)//50), int((max(ys)+20)//50)+1):
            G.setdefault((gx,gy),[]).append(i)
for cell,idxs in G.items():
    for ii in range(len(idxs)):
        for jj in range(ii+1,len(idxs)):
            a,b=objs[idxs[ii]],objs[idxs[jj]]
            if a["net"]!=b["net"] or f(idxs[ii])==f(idxs[jj]): continue
            if touch(a,b): u(idxs[ii],idxs[jj])
from collections import defaultdict
isl=defaultdict(set)
for i,o in enumerate(objs):
    if o["k"]=="P" and o["net"]: isl[o["net"]].add(f(i))
print("net -> islands:")
for k in sorted(isl): print(" ",k,len(isl[k]))
from collections import defaultdict as dd
grp=dd(list)
for i,o in enumerate(objs):
    if o["net"] in ("CH4_N","V_COM"): grp[(o["net"],f(i))].append(o)
for (net,root),items in grp.items():
    print("==",net,root,len(items))
    for o in items[:12]:
        if o["k"]=="T": print("   T",(round(o["x1"],1),round(o["y1"],1)),(round(o["x2"],1),round(o["y2"],1)),"L%d"%o["lay"])
        else: print("  ",o["k"],(round(o["x"],1),round(o["y"],1)),o.get("tag",""))
# pad 是否在自己网络上
print("--- pad net check ---")
bad=0
for i,o in enumerate(objs):
    if o["k"]=="P" and o["net"]:
        pass
print("done")
