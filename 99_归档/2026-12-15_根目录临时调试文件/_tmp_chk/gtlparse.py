import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
raw=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read()
# aperture defs
aps=dict((m[1],(m[0],m[2])) for m in re.findall(r"%ADD(\d+)([A-Z]+),([^*]+)\*%",raw))
toks=raw.split("*")
cur=None; last=None; segs=[]; flash=[]
for t in toks:
    t=t.strip()
    m=re.match(r"G54D(\d+)$",t)
    if m: cur=m.group(1); continue
    m=re.match(r"G54D(\d+)$",t.rstrip("*"))
    if m: cur=m.group(1); continue
    m=re.match(r"^(?:G01)?X(-?\d+)Y(-?\d+)(D0[123])$",t)
    if not m: continue
    x,y=int(m.group(1))/1e5,int(m.group(2))/1e5
    xm,ym=x/0.0254,y/0.0254
    op=m.group(3)
    if op=="D02": last=(xm,ym)
    elif op=="D01" and last: segs.append((cur,last[0],last[1],xm,ym)); last=(xm,ym)
    elif op=="D03": flash.append((cur,xm,ym)); last=None
print("segs",len(segs),"flash",len(flash))
def near(x,y,r):
    out=[]
    for s in segs:
        # distance from point to segment
        ax,ay,bx,by=s[1],s[2],s[3],s[4]
        dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
        t=0 if L2==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L2))
        px,py=ax+t*dx,ay+t*dy
        if (px-x)**2+(py-y)**2<=r*r: out.append((round(((px-x)**2+(py-y)**2)**0.5,1),s))
    return out
for name,(x,y) in {"A(73.081,70.364)":(73.081,70.364),"B(72.756,71.5)":(72.756,71.5),"C(62.23,54.102)":(62.23,54.102),"D(66.055,53.34)":(66.055,53.34)}.items():
    print("==",name)
    for dist,s in sorted(near(x,y,30))[:12]:
        print("  d=%.2f D%s"% (dist,s[0]),round(s[1],4),round(s[2],4),"->",round(s[3],4),round(s[4],4),"ap:",aps.get(s[0]))
# pad flashes near U4.12, RPD4.1, U5.12
for name,(x,y) in {"U4.12":(59.563,56.0756),"RPD4.1":(66.055,52.07),"RPD4.2":(68.055,52.07),"U5.12":(72.756,70.364),"U5.11":(73.406,70.364)}.items():
    fl=[f for f in flash if abs(f[1]-x/0.0254)<60 and abs(f[2]-y/0.0254)<60]
    print(name,fl[:6], aps.get(fl[0][0]) if fl else "")
