import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
L=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read().splitlines()
# aperture defs
ap={m[0]:(m[1],m[2]) for m in re.findall(r"%ADD(\d+)([A-Z]),([0-9.X]+)\*%",open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read())}
segs=[];cur=None;last=None
D=None
for l in L:
    m=re.match(r"G54D(\d+)\*",l)
    if m: D=m.group(1); 
    if l.startswith("G36"): break
    coords=re.findall(r"X(-?\d+)Y(-?\d+)",l)
    if not coords: continue
    # only single-point lines
    x,y=int(coords[0][0])/1e5,int(coords[0][1])/1e5
    xm,ym=x/0.0254,y/0.0254
    if "D02" in l: last=(xm,ym)
    elif "D01" in l and last: segs.append((D,last[0],last[1],xm,ym)); last=(xm,ym)
    elif "D03" in l: last=None
def near(x,y,r): return [s for s in segs if (abs(s[1]-x)<r and abs(s[2]-y)<r) or (abs(s[3]-x)<r and abs(s[4]-y)<r)]
for name,(x,y) in {"U4.12":(2345,2207.7),"RPD4.1":(2600.6,2050),"U5.12":(2864.4,2770.2),"U5.11":(2890,2770.2)}.items():
    print("==",name, "segs:",len(near(x,y,120)))
    for s in near(x,y,120):
        print("  D%s"%s[0],round(s[1],1),round(s[2],1),"->",round(s[3],1),round(s[4],1))
