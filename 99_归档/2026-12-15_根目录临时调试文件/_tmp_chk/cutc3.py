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
    k,v=aps.get(ap,("C","0.2")); return float(v.split("X")[0])/0.0254
def rect(ap):
    k,v=aps.get(ap,("C","0.5")); s=v.split("X")
    return (float(s[0])/0.0254, (float(s[1]) if len(s)>1 else float(s[0]))/0.0254)
tgt=('44',2599.083070866142,2130.0,2370.0,2130.0)
print("target width mil:",w("44"))
print("flashes near x=2495,y=2207:",[(f[0],round(f[1],1),round(f[2],1)) for f in flash if abs(f[1]-2495)<30 and abs(f[2]-2207.7)<30])
def seg_dist(px,py,s):
    ax,ay,bx,by=s[1],s[2],s[3],s[4]
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
for xm in (2520,2530,2550,2570):
    py=2130.0; best=(1e9,None)
    for s in segs:
        if s is tgt or s==tgt or (abs(s[2]-2130)<0.2 and abs(s[4]-2130)<0.2 and abs(max(s[1],s[3])-2599.08)<0.1): continue
        dd=seg_dist(xm,py,s)-((w(s[0])+w(tgt[0]))/2)
        if dd<best[0]: best=(dd,("seg",round(s[1],1),round(s[2],1),round(s[3],1),round(s[4],1)))
    for ap,fx,fy in flash:
        r=rect(ap); dx=max(abs(xm-fx)-r[0]/2,0); dy=max(abs(py-fy)-r[1]/2,0)
        dd=math.hypot(dx,dy)-w(tgt[0])/2
        if dd<best[0]: best=(dd,("pad",ap,round(fx,1),round(fy,1)))
    print("x=%d mil rel %.2f mm  nearest %.1f mil"%(xm,xm*0.0254-25.4,best[0]),best[1])
