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
pr="000e899bbf339f4e"
cnt=collections.Counter()
for h,bd in secs[pr]:
    if h.get("type")=="PAD_NET":
        cnt[bd.get("padNet")]+=1
print("PCB pads on VREF_4:",cnt.get("VREF_4",0),"GND pads:",cnt.get("GND",0))
# render schematic zoom
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
pg="81f817f4de4c638f"
wires=collections.defaultdict(list)
for h,bd in secs[pg]:
    if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd:
        wires[bd["lineGroup"]].append((bd["startX"],bd["startY"],bd["endX"],bd["endY"]))
wire_net={}; labels=[]
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET":
        wire_net[bd.get("parentId")]=bd.get("value"); labels.append((bd.get("x"),bd.get("y"),bd.get("value")))
fig,ax=plt.subplots(figsize=(9,7),dpi=130)
for g,segs in wires.items():
    for x1,y1,x2,y2 in segs:
        ax.plot([x1,x2],[y1,y2],color="tab:blue",lw=1.2)
    n=wire_net.get(g,"")
    if n:
        # label at attr position
        for x,y,nn in labels:
            pass
for x,y,v in labels:
    if x is not None and y is not None:
        ax.text(x,y,v,fontsize=7,color="darkred",ha="center",va="bottom")
# pins of U5 unit D at (980,-170) rot0, unit .4 pins 12,13,14
for num,lx,ly in (("12",-40,10),("13",-40,-10),("14",40,0)):
    ax.plot([980+lx],[ -170+ly],marker="o",color="red",ms=6); ax.text(980+lx, -170+ly, "U5."+num, fontsize=8, color="red")
for num,lx,ly in (("1",-20,0),("2",20,0)):
    ax.plot([890+ly],[ -130+lx],marker="s",color="green",ms=6); ax.text(890+ly, -130+lx, "RPD4."+num,fontsize=8,color="green")
ax.plot([600],[-275],marker="^",color="purple",ms=7); ax.text(600,-275,"U4.12",fontsize=8,color="purple")
ax.set_xlim(560,1100); ax.set_ylim(-330,-60); ax.invert_yaxis(); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_title("Schematic zoom: VREF_4 / U5 unit D / RPD4 / U4.12")
fig.savefig(r"E:\比赛\挑战杯\_tmp_chk\vref4_zoom.png",bbox_inches="tight"); print("saved")
