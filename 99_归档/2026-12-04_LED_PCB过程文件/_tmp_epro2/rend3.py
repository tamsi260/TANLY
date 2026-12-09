import json,sys,math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
trk=[];via=[]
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
        trk.append((bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]))
    elif hd.get("type")=="VIA":
        via.append((bd["netName"],bd["centerX"],bd["centerY"],bd["viaDiameter"]))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]; pads.append((p["x"],p["y"],sh[1],sh[2],p["rot"],p["layer"],p["net"]))
for p in D["standalonePads"]:
    if p.get("metal"): pads.append((p["x"],p["y"],p["shape"][1],p["shape"][2],p["rot"],p["layer"],p["net"]))
nets=sorted({t[0] for t in trk})
cmap={n:c for n,c in zip(nets,plt.cm.tab20.colors*3)}
for lay,fname,title in ((1,"fix3_top.png","Top"),(2,"fix3_bottom.png","Bottom")):
    fig,ax=plt.subplots(figsize=(10,10),dpi=150)
    th=[k*math.pi/180 for k in range(721)]
    ax.plot([2000+787.4*math.cos(a) for a in th],[2000+787.4*math.sin(a) for a in th],"k--",lw=1)
    for n,ly,x1,y1,x2,y2,w in trk:
        if ly!=lay: continue
        ax.plot([x1,x2],[y1,y2],color=cmap.get(n,"gray"),lw=w*0.45,solid_capstyle="round",alpha=0.8)
    for x,y,w,h,rot,pl,n in pads:
        if pl!=lay: continue
        r=Rectangle((x-w/2,y-h/2),w,h,angle=rot,rotation_point="center",facecolor=cmap.get(n,"lightgray"),edgecolor="k",lw=0.3,alpha=0.9)
        ax.add_patch(r)
    for n,x,y,d in via:
        ax.plot([x],[y],marker="o",ms=max(2,d*0.2),color=cmap.get(n,"gray"),mec="k",mew=0.2)
    ax.set_xlim(1180,2820); ax.set_ylim(1180,2820); ax.set_aspect("equal")
    ax.set_title(f"{title} copper + pads (mil) - after full fix")
    ax.grid(alpha=0.2)
    fig.savefig(fname,bbox_inches="tight"); plt.close(fig)
print("ok")
