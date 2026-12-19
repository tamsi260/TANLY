import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
raw=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read()
aps=dict((m[1],(m[0],m[2])) for m in re.findall(r"%ADD(\d+)([A-Z]+),([^*]+)\*%",raw))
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
def near(xm,ym,r):
    out=[]
    for s in segs:
        ax,ay,bx,by=s[1],s[2],s[3],s[4]
        dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
        t=0 if L2==0 else max(0,min(1,((xm-ax)*dx+(ym-ay)*dy)/L2))
        px,py=ax+t*dx,ay+t*dy
        dist=((px-xm)**2+(py-ym)**2)**0.5
        if dist<=r: out.append((dist,s))
    return out
for name,(xmm,ymm) in {"A(73.081,70.364)":(73.081,70.364),"B(72.756,71.5)":(72.756,71.5),"C(62.23,54.102)":(62.23,54.102),"D(66.055,53.34)":(66.055,53.34),"E(64.0,54.102)":(64.0,54.102)}.items():
    xm,ym=xmm/0.0254,ymm/0.0254
    print("==",name,"  mil=",round(xm,1),round(ym,1))
    for dist,s in sorted(near(xm,ym,25))[:10]:
        ap=aps.get(s[0],"")
        print("  d=%.2f mil D%s"%(dist,s[0]),round(s[1],1),round(s[2],1),"->",round(s[3],1),round(s[4],1),"ap:",ap)
print("apertures of interest:",{k:aps.get(k) for k in ("14","22","40")})
