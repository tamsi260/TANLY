import json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

D = json.load(open(r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
CX, CY, RAD = 2000, 2000, 787.4
nets = sorted({l["net"] for l in D["lines"]} | {p["net"] for c in D["comps"] for p in c["pins"] if p["net"]})
cmap = plt.get_cmap("tab20")
colors = {n: cmap(i % 20) for i, n in enumerate(nets)}
colors["V_COM"] = (0.85, 0.1, 0.1, 1.0)
colors["CH1_N"] = (0.2, 0.45, 0.85, 1.0)
colors["CH3_N"] = (0.1, 0.6, 0.3, 1.0)
colors["CH6_MID"] = (0.8, 0.3, 0.8, 1.0)

def rpts(cx, cy, w, h, rot):
    a = math.radians(rot); c, s = math.cos(a), math.sin(a)
    return [(cx+px*c-py*s, cy+px*s+py*c) for px, py in
            [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]

fig, ax = plt.subplots(figsize=(10, 9), dpi=160)
ax.add_patch(Circle((CX,CY), RAD, fill=False, ec="k", lw=1.6, ls="--"))
for l in D["lines"]:
    ax.plot([l["x1"],l["x2"]],[l["y1"],l["y2"]], color=colors.get(l["net"],"k"),
            lw=max(1.0, l["w"]*0.5), solid_capstyle="round", alpha=0.85, zorder=2)
for c in D["comps"]:
    for p in c["pins"]:
        sh = p["shape"]
        ax.add_patch(Polygon(rpts(p["x"],p["y"],sh[1],sh[2],p["rot"]), closed=True,
                             fc=colors.get(p["net"],(0.75,0.75,0.75,0.9)), ec="k", lw=0.5, alpha=0.85, zorder=3))
        ax.text(p["x"], p["y"], str(c["des"]) + "." + str(p["num"]), fontsize=4.5,
                ha="center", va="center", zorder=7)
for v in D["vias"]:
    ax.add_patch(Circle((v["x"],v["y"]), v["pad"]/2, fc=colors.get(v["net"],"k"), ec="k", lw=0.4, zorder=4))

# highlight the two offending tracks
hl = {"e21da1", "7a46b3", "8e4f7b", "361ded"}
for l in D["lines"]:
    if l["id"][:6] in hl:
        ax.plot([l["x1"],l["x2"]],[l["y1"],l["y2"]], color="orange" if l["id"][:6]=="8e4f7b" else "gold",
                lw=max(4, l["w"]*1.6), solid_capstyle="round", alpha=0.55, zorder=5)
ax.annotate("V_COM(15mil) crosses\nJ1.2 CH1_N pad -> SHORT", xy=(2412, 1806), xytext=(2250, 1630),
            fontsize=7, color="darkred",
            arrowprops=dict(arrowstyle="->", color="darkred", lw=1.0))
ax.annotate("CH6_MID track + via68\ninside J1.4 CH3_N pad\n-> SHORT", xy=(2392, 1950), xytext=(2200, 2110),
            fontsize=7, color="purple",
            arrowprops=dict(arrowstyle="->", color="purple", lw=1.0))
ax.annotate("J1.9 / J1.10 shell pads\n1.06mm outside board edge", xy=(2700, 2385), xytext=(2230, 2440),
            fontsize=7, color="black",
            arrowprops=dict(arrowstyle="->", color="black", lw=1.0))
ax.set_xlim(2180, 2800); ax.set_ylim(1560, 2520)
ax.set_aspect("equal")
ax.set_title("J1 area (mil): red=V_COM  blue=CH1_N  green=CH3_N  purple=CH6_MID", fontsize=8)
ax.grid(True, lw=0.2, alpha=0.3)
fig.tight_layout(); fig.savefig(r"E:\比赛\挑战杯\_tmp_epro2\zoom_j1.png")
print("ok")
