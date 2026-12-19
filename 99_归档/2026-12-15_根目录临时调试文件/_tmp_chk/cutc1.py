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
    k,v=aps.get(ap,("C","0.2")); return float(v.split("X")[0])
def rect(ap):
    k,v=aps.get(ap,("C","0.5")); s=v.split("X")
    return (float(s[0]),float(s[1]) if len(s)>1 else float(s[0]))
# find all segs on y=2130
cand=[s for s in segs if abs(s[2]-2130)<0.2 and abs(s[4]-2130)<0.2]
for s in cand: print("y2130 seg:",s,aps.get(s[0]))
