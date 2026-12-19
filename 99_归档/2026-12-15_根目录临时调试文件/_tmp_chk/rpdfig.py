import json,sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
pads=G["pads"]; lines=G["lines"]
fig,ax=plt.subplots(figsize=(4.2,10),dpi=150)
for l in lines:
    if l["layerId"]!=1: continue
    ax.plot([l["startX"],l["endX"]],[l["startY"],l["endY"]],color="#3a6ea5" if l["netName"]!="GND" else "#bbbbbb",lw=1.4)
for p in pads:
    c="red" if (p["des"]=="RPD4") else ("#888888" if p["net"]=="GND" else "#3a6ea5")
    ax.add_patch(Rectangle((p["x"]-p["w"]/2,p["y"]-p["h"]/2),p["w"],p["h"],facecolor=c,edgecolor="k",lw=0.4,alpha=0.85))
    if p["des"].startswith("RPD"):
        ax.text(p["x"]-40,p["y"],p["des"],fontsize=8,ha="right",va="center")
for x in (2600.6,2679.4):
    ax.axvline(x,ls=":",lw=0.6,color="gray")
ax.text(2600.6,2590,"pad1",fontsize=7,ha="center")
ax.text(2679.4,2590,"pad2",fontsize=7,ha="center")
ax.set_xlim(2560,2700); ax.set_ylim(1490,2610); ax.set_aspect("equal"); ax.grid(alpha=0.25)
ax.set_title("RPD1-RPD7 (RPD4 red = bug)",fontsize=9)
fig.savefig("rpd_column.png",bbox_inches="tight"); plt.close(fig)
print("ok")

