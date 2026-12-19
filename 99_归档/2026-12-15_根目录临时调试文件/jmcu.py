import json,sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib import font_manager
sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"]=["Microsoft YaHei","DejaVu Sans"]
G=json.load(open(r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\cb3_geom.json",encoding="utf-8"))
pads=G["pads"]; lines=G["lines"]; vias=G["vias"]
nets=sorted({p["net"] for p in pads})
cmap={n:c for n,c in zip(nets,plt.cm.tab20.colors*6)}
fig,ax=plt.subplots(figsize=(10,12),dpi=150)
for l in lines:
    if l["layerId"]!=1: continue
    ax.plot([l["startX"],l["endX"]],[l["startY"],l["endY"]],color=cmap.get(l["netName"],"#bbbbbb"),lw=1.5,solid_capstyle="round",alpha=0.9)
for p in pads:
    if p["layer"]!=1: 
        ax.add_patch(Rectangle((p["x"]-p["w"]/2,p["y"]-p["h"]/2),p["w"],p["h"],angle=p["ang"],rotation_point="center",facecolor="#eeeeee",edgecolor="#999",lw=0.3))
        continue
    ax.add_patch(Rectangle((p["x"]-p["w"]/2,p["y"]-p["h"]/2),p["w"],p["h"],angle=p["ang"],rotation_point="center",facecolor=cmap.get(p["net"],"#dddddd"),edgecolor="k",lw=0.3,alpha=0.9))
for v in vias:
    ax.plot([v["centerX"]],[v["centerY"]],marker="o",ms=3,color=cmap.get(v["netName"],"#999999"),mec="k",mew=0.2)
for p in pads:
    if p["des"]=="J_MCU_R":
        lbl=f"{p['num']} {p['net'] or '-'}"
        ax.text(1940,p["y"],lbl,fontsize=8,va="center",color="black")
        ax.plot([1850],[p["y"]],"k+",ms=6)
ax.set_xlim(1700,2500); ax.set_ylim(1350,3050); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_title("J_MCU_R 顶铜（X 1700-2500, Y 1350-3050 mil）")
fig.savefig("j_mcu_r_top.png",bbox_inches="tight"); plt.close(fig)
print("ok")
