import json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
import numpy as np

D = json.load(open(r"E:\姣旇禌\鎸戞垬鏉痋_tmp_epro2\full_dump_fixed.json", encoding="utf-8-sig"))
CX, CY, RAD = 2000, 2000, 787.4

nets = sorted({l["net"] for l in D["lines"]} | {p["net"] for c in D["comps"] for p in c["pins"] if p["net"]})
cmap = plt.get_cmap("tab20")
colors = {n: cmap(i % 20) for i, n in enumerate(nets)}
colors["TH_PAD"] = (0.55, 0.55, 0.55, 1.0)
colors["V_COM"] = (0.85, 0.1, 0.1, 1.0)

def rpts(cx, cy, w, h, rot):
    a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    out=[]
    for px,py in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]:
        out.append((cx+px*c-py*s, cy+px*s+py*c))
    return out

for layer, fname, title in [(1, "fix_top.png", "Top copper"), (2, "fix_bottom.png", "Bottom copper")]:
    fig, ax = plt.subplots(figsize=(11,11), dpi=130)
    ax.add_patch(Circle((CX,CY), RAD, fill=False, ec="k", lw=2, ls="--"))
    for l in D["lines"]:
        if l["layer"] != layer: continue
        ax.plot([l["x1"],l["x2"]],[l["y1"],l["y2"]], color=colors.get(l["net"],"k"),
                lw=max(1.0, l["w"]*0.55), solid_capstyle="round", alpha=0.9, zorder=2)
    for c in D["comps"]:
        for p in c["pins"]:
            if p["layer"] != layer: continue
            sh=p["shape"]; 
            if sh[0] in ("RECT","ROUNDRECT"):
                ax.add_patch(Polygon(rpts(p["x"],p["y"],sh[1],sh[2],p["rot"]), closed=True,
                                     fc=colors.get(p["net"],(0.6,0.6,0.6,1)), ec="k", lw=0.3, alpha=0.75, zorder=3))
    for v in D["vias"]:
        ax.add_patch(Circle((v["x"],v["y"]), v["pad"]/2, fc=colors.get(v["net"],"k"), ec="k", lw=0.2, alpha=0.8, zorder=4))
    for c in D["comps"]:
        ax.text(c["x"], c["y"], c["des"], fontsize=6, ha="center", va="center", zorder=6,
                bbox=dict(fc="white", ec="none", alpha=0.55, pad=0.5))
    ax.set_xlim(CX-RAD-40, CX+RAD+40); ax.set_ylim(CY-RAD-40, CY+RAD+40)
    ax.set_aspect("equal"); ax.set_title(f"LED椹卞姩鏉?PCB1 - {title} (unit: mil)")
    ax.grid(True, lw=0.2, alpha=0.3)
    fig.tight_layout(); fig.savefig(r"E:\姣旇禌\鎸戞垬鏉痋_tmp_epro2\\"+fname)
    plt.close(fig)
print("ok")

