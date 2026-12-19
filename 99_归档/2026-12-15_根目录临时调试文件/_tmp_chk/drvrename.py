import json,sys,math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]; lines=G["lines"]; vias=G["vias"]
nets=sorted({p["net"] for p in pads})
cmap={n:c for n,c in zip(nets,plt.cm.tab20.colors*6)}
def draw(ax,X0,X1,Y0,Y1,layers=(1,),title=""):
    for l in lines:
        if l["layerId"] not in layers: continue
        ax.plot([l["startX"],l["endX"]],[l["startY"],l["endY"]],color=cmap.get(l["netName"],"#bbbbbb"),lw=1.6,solid_capstyle="round",alpha=0.9)
    for p in pads:
        if p["layer"]!=1 and layers==(1,): pass
        ax.add_patch(Rectangle((p["x"]-p["w"]/2,p["y"]-p["h"]/2),p["w"],p["h"],angle=p["ang"],rotation_point="center",facecolor=cmap.get(p["net"],"#dddddd"),edgecolor="k",lw=0.3,alpha=0.9))
    for v in vias:
        ax.plot([v["centerX"]],[v["centerY"]],marker="o",ms=3,color=cmap.get(v["netName"],"#999999"),mec="k",mew=0.2)
    ax.set_xlim(X0,X1); ax.set_ylim(Y0,Y1); ax.set_aspect("equal"); ax.grid(alpha=0.25); ax.set_title(title,fontsize=10)
# whole board
fig,ax=plt.subplots(figsize=(12,9),dpi=150)
draw(ax,900,5050,400,3800,title="LED driver board - top copper (mil)")
ax.add_patch(Rectangle((1000,528),3937,3149,fill=False,ec="k",lw=1.2))
for n,(x,y) in {"U4.12":(2345,2207.7),"RPD4.1":(2600.6,2050),"U5.12":(2864.4,2770.2)}.items():
    ax.plot([x],[y],"r*",ms=9); ax.text(x,y+45,n,color="red",fontsize=8,ha="center")
fig.savefig("driver_board_top.png",bbox_inches="tight"); plt.close(fig)
# zoom A: U4.12 + RPD4.1
fig,ax=plt.subplots(figsize=(11,6),dpi=150)
draw(ax,2280,2700,1980,2280,title="Zoom: U4.12 & RPD4.1 (red X = cut points)")
for n,(x,y) in {"U4.12":(2345,2207.7),"RPD4.1":(2600.6,2050),"RPD4.2":(2679.4,2050)}.items():
    ax.plot([x],[y],"k.",ms=4); ax.text(x,y+22,n,fontsize=8,ha="center",color="k")
for cx,cy,lbl in [(2450,2130,"C"),(2600.6,2100,"D")]:
    ax.plot([cx],[cy],"rX",ms=10,mew=2); ax.text(cx+8,cy+10,"cut "+lbl,color="red",fontsize=8)
fig.savefig("driver_zoom_U4_RPD4.png",bbox_inches="tight"); plt.close(fig)
# zoom B: U5.12 + U5.11
fig,ax=plt.subplots(figsize=(11,6),dpi=150)
draw(ax,2760,2960,2640,2950,title="Zoom: U5.12 & U5.11 (red X = cut points)")
for n,(x,y) in {"U5.12":(2864.4,2770.2),"U5.11":(2890,2770.2)}.items():
    ax.plot([x],[y],"k.",ms=4); ax.text(x,y-18,n,fontsize=8,ha="center",color="k")
for cx,cy,lbl in [(2877.2,2770.2,"A"),(2857.2,2815.0,"B")]:
    ax.plot([cx],[cy],"rX",ms=10,mew=2); ax.text(cx+4,cy+8,"cut "+lbl,color="red",fontsize=8)
fig.savefig("driver_zoom_U5.png",bbox_inches="tight"); plt.close(fig)
print("ok")
