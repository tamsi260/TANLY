import re,sys,os,math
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
    xm,ym=x/0.0254,y/0.0254
    op=m.group(3)
    if op=="D02": last=(xm,ym)
    elif op=="D01" and last: segs.append((cur,last[0],last[1],xm,ym)); last=(xm,ym)
    elif op=="D03": flash.append((cur,xm,ym)); last=None
def w(ap):
    k,v=aps.get(ap,("C","0.2")); s=v.split("X"); ww=float(s[0]) if k=="C" else float(s[0]); return ww
def rect(ap):
    k,v=aps.get(ap,("C","0.5")); s=v.split("X")
    if k=="C": return (float(s[0]),float(s[0]))
    return (float(s[0]),float(s[1]))
# target segment (2370,2130)-(2599.1,2130)
tgt=None
for s in segs:
    if abs(s[2]-2130)<0.2 and abs(s[4]-2130)<0.2 and s[1]>2300 and s[3]<2650:
        tgt=s; break
print("target seg:",tgt, aps.get(tgt[0]) if tgt else None)
def seg_dist(px,py,s):
    ax,ay,bx,by=s[1],s[2],s[3],s[4]
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
# candidate points along segment x from 2510 to 2590 (mil), avoid ends
print("x_mil   x_mm(rel)   nearest_other_copper(mil)  what")
for xm in range(2510,2600,10):
    py=2130.0
    best=(1e9,None)
    for s in segs:
        if s is tgt: continue
        dd=seg_dist(xm,py,s)-((w(s[0])+w(tgt[0]))/2)
        if dd<best[0]: best=(dd,("seg",round(s[1],1),round(s[2],1),round(s[3],1),round(s[4],1)))
    for ap,fx,fy in flash:
        r=rect(ap); 
        # distance point to rect
        dx=max(abs(xm-fx)-r[0]/2,0); dy=max(abs(py-fy)-r[1]/2,0)
        dd=math.hypot(dx,dy)-w(tgt[0])/2
        if dd<best[0]: best=(dd,("pad",ap,round(fx,1),round(fy,1)))
    print(xm, round((xm*0.0254-25.4),2), round(best[0],1), best[1])
