import re,sys,os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
raw=open(os.path.join(d,"Gerber_TopLayer.GTL"),encoding="utf-8").read()
# apertures
aps={}
for m in re.finditer(r"%ADD(\d+)([A-Z]+),([^*]+)\*%",raw):
    aps[m.group(1)]=(m.group(2),m.group(3))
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
    k,v=aps.get(ap,("C","0.2")); 
    return float(v.split("X")[0]) if "," in v else 0.2
def padrect(ap):
    k,v=aps.get(ap,("C","0.5"))
    if k=="O": return (float(v.split("X")[0]),float(v.split("X")[1]))
    if k=="R": return (float(v.split("X")[0]),float(v.split("X")[1]))
    return (float(v.split("X")[0]),float(v.split("X")[0]))
def panel(fname,x0,x1,y0,y1,cuts,title):
    fig,ax=plt.subplots(figsize=(11,7),dpi=150)
    for ap,ax1,ay1,bx,by in segs:
        if max(ax1,bx)<x0 or min(ax1,bx)>x1 or max(ay1,by)<y0 or min(ay1,by)>y1: continue
        w=width(ap)
        ax.plot([ax1,bx],[ay1,by],"#1f77b4",lw=max(2,w/0.0254*0.10),solid_capstyle="round")
    for ap,x,y in flash:
        if not (x0<=x<=x1 and y0<=y<=y1): continue
        w,h=padrect(ap)
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,facecolor="#bbbbbb",edgecolor="k",lw=0.5,alpha=0.9))
    for lab,x,y in cuts:
        ax.plot([x],[y],"rX",ms=10,mew=2.2)
        ax.text(x,y+0.18,lab,color="red",fontsize=9,ha="center",va="bottom",fontweight="bold")
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_xlabel("X (mm, from board lower-left corner)"); ax.set_ylabel("Y (mm)")
    ax.set_title(title,fontsize=10)
    fig.savefig(fname,bbox_inches="tight"); plt.close(fig)
BX,BY=25.4,13.4112
def rel(x,y): return (x-BX,y-BY)
# panel 1: U4.12 / RPD4.1  (mm EasyEDA)
C=(62.23,54.102); D=(66.055,53.34)
panel("gerber_cut_u4_rpd4.png",58,70,49,58,[("cut C",C[0]-BX,C[1]-BY),("cut D",D[0]-BX,D[1]-BY)],
      "Gerber top copper: U4.12 -> RPD4.1 (mm from board corner)")
# panel 2: U5.12 / U5.11
A=(73.081,70.364); B=(72.756,71.5)
panel("gerber_cut_u5.png",70,76,68,74.5,[("cut A",A[0]-BX,A[1]-BY),("cut B",B[0]-BX,B[1]-BY)],
      "Gerber top copper: U5.12 / U5.11 (mm from board corner)")
print("ok")
