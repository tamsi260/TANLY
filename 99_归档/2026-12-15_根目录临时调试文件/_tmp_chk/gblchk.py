import re,sys,os
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
raw=open(os.path.join(d,"Gerber_BottomLayer.GBL"),encoding="utf-8").read()
toks=raw.split("*"); cur=None; last=None; flash=[]; segs=[]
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
print("GBL flash",len(flash),"segs",len(segs))
for name,(x,y) in {"U4.12":(59.563,56.0756),"RPD4.1":(66.055,52.07),"RPD4.2":(68.055,52.07),"U5.12":(72.756,70.364)}.items():
    xm,ym=x/0.0254,y/0.0254
    fl=[f for f in flash if abs(f[1]-xm)<50 and abs(f[2]-ym)<50]
    print(name,"near GBL flash:",[(round(f[1],1),round(f[2],1)) for f in fl])
# NPTH hits
for l in open(os.path.join(d,"Drill_NPTH_Through.DRL"),encoding="utf-8",errors="ignore"):
    if re.match(r"X-?[\d.]+Y",l.strip()): print("NPTH",l.strip())
