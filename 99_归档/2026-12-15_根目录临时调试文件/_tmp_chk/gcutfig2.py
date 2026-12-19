import re,sys,os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
raw=open(os.path.join(d,"Gerber_TopLayer.GTL"),encoding="utf-8").read()
aps={}
for m in re.finditer(r"%ADD(\d+)([A-Z]+),([^*]+)\*%",raw): aps[m.group(1)]=(m.group(2),m.group(3))
toks=raw.split("*"); cur=None; last=None; segs=[]; flash=[]
for t in toks:
    t=t.strip()
    m=re.match(r"G54D(\d+)$",t)
    if m: cur=m.group(1); continue
    m=re.match(r"^(?:G01)?X(-?\d+)Y(-?\d+)(D0[123])$",t)
    if not m: continue
    x,y=int(m.group(1))/1e5,int(m.group(2))/1e5
    op=m.group(3)
    if op=="D02": last=(x,y)
    elif op=="D01" and last: segs.append((cur,last[0],last[1],x,y)); last=(x,y)
    elif op=="D03": flash.append((cur,x,y)); last=None
def width(ap):
    k,v=aps.get(ap,("C","0.2")); return float(v.split("X")[0]) if "," in v else 0.2
def padrect(ap):
    k,v=aps.get(ap,("C","0.5")); parts=v.split("X")
    return (float(parts[0]),float(parts[1]) if len(parts)>1 else float(parts[0]))
BX,BY=25.4,13.4112
def r(x,y): return x-BX,y-BY
def panel(fname,x0,x1,y0,y1,cuts,title,pads):
    fig,ax=plt.subplots(figsize=(10,7),dpi=150)
    for ap,ax1,ay1,bx,by in segs:
        ax1,ay1=r(ax1,ay1); bx,by=r(bx,by)
        if max(ax1,bx)<x0 or min(ax1,bx)>x1 or max(ay1,by)<y0 or min(ay1,by)>y1: continue
        ax.plot([ax1,bx],[ay1,by],"#1f77b4",lw=max(2,width(ap)/0.0254*0.08),solid_capstyle="round")
    for ap,x,y in flash:
        x,y=r(x,y)
        if not (x0<=x<=x1 and y0<=y<=y1): continue
        w,h=padrect(ap)
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,facecolor="#cccccc",edgecolor="k",lw=0.5,alpha=0.95))
    for lab,x,y in cuts:
        ax.plot([x],[y],"rX",ms=11,mew=2.2)
        txt=f"{lab}\n({x:.2f},{y:.2f})"
        ax.annotate(txt,(x,y),textcoords="offset points",xytext=(0,14),ha="center",color="red",fontsize=8,fontweight="bold")
    for lab,x,y in pads:
        ax.text(x,y,lab,fontsize=8,ha="center",va="center",color="k",bbox=dict(fc="white",ec="none",alpha=0.7,pad=0.5))
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_xlabel("X (mm from board lower-left corner)"); ax.set_ylabel("Y (mm)")
    ax.set_title(title,fontsize=10)
    fig.savefig(fname,bbox_inches="tight"); plt.close(fig)
C=r(62.23,54.102); D=r(66.055,53.34)
panel("gerber_cut_u4_rpd4.png",32,46,35,46,
      [("cut C",C[0],C[1]),("cut D",D[0],D[1])],
      "Gerber top copper: U4.12 -> RPD4.1 (mm from board lower-left)",
      [("U4.12",*r(59.563,56.0756)),("RPD4.1",*r(66.055,52.07)),("RPD4.2",*r(68.055,52.07))])
A=r(73.081,70.364); B=r(72.756,71.5)
panel("gerber_cut_u5.png",44,56,50,60,
      [("cut A",A[0],A[1]),("cut B",B[0],B[1])],
      "Gerber top copper: U5.12 / U5.11 (mm from board lower-left)",
      [("U5.12",*r(72.756,70.364)),("U5.11",*r(73.406,70.364))])
print("C,D rel:",C,D,"A,B rel:",A,B)
