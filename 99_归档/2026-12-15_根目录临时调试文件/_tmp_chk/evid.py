import json,sys,collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; recs=[]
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
    if h.get("type")=="DOCHEAD": page=(bd or {}).get("uuid"); continue
    if page=="81f817f4de4c638f": recs.append((h,bd))
lines=[bd for h,bd in recs if h.get("type")=="LINE" and isinstance(bd,dict) and "lineGroup" in bd]
lab=collections.defaultdict(set)
for h,bd in recs:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET":
        lab[bd.get("parentId")].add((bd.get("value"),bd.get("x"),bd.get("y")))
def col(g):
    s={v for v,_,_ in lab.get(g,())}
    if len(s)>1: return "red"
    n=next(iter(s)) if s else ""
    if n=="GND": return "#888888"
    if "VREF" in n: return "#1f77b4"
    if n=="V_DAC": return "#ff7f0e"
    return "#cccccc"
X0,X1,Y0,Y1=560,1060,-320,-80
fig,ax=plt.subplots(figsize=(12,6),dpi=150)
for L in lines:
    if not (X0<=L["startX"]<=X1 and X0<=L["endX"]<=X1 and Y0<=L["startY"]<=Y1 and Y0<=L["endY"]<=Y1): continue
    ax.plot([L["startX"],L["endX"]],[L["startY"],L["endY"]],color=col(L.get("lineGroup")),lw=2.2)
for g,ls in lab.items():
    for v,x,y in ls:
        if x is None or not (X0<=x<=X1 and Y0<=y<=Y1): continue
        ax.text(x,y,v,fontsize=7,ha="center",va="bottom",color="darkred" if v=="GND" else ("#1f77b4" if "VREF" in v else ("#ff7f0e" if v=="V_DAC" else "gray")),bbox=dict(fc="white",ec="none",alpha=0.7,pad=0.5))
pins={"U4.12(VREF4-Y3)":(600,-275),"U5.12(IND+)":(940,-160),"U5.13(FB_4)":(940,-180),"U5.14(OPOUT_4)":(1020,-170),
"U6.12(GND)":(1360,-160),"RPD4.1":(890,-150),"RPD4.2":(890,-110),"U6.13":(1360,-180),"U6.14":(1440,-170)}
for n,(x,y) in pins.items():
    if X0<=x<=X1 and Y0<=y<=Y1:
        ax.plot([x],[y],"ko",ms=4)
        ax.text(x,y-4,n,fontsize=7,ha="center",va="top",color="black")
ax.set_xlim(X0,X1); ax.set_ylim(Y0,Y1); ax.grid(alpha=0.25); ax.set_aspect("equal")
ax.set_title("Schematic (board2) around VREF_4: red wire = has BOTH VREF_4 and GND labels")
fig.savefig(r"E:\比赛\挑战杯\_tmp_chk\vref4_evidence.png",bbox_inches="tight")
print("ok")
