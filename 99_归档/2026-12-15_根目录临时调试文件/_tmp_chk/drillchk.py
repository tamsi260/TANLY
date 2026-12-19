import re,sys,glob,os
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
def parse_drl(p):
    hits=[]
    for l in open(p,encoding="utf-8",errors="ignore"):
        m=re.match(r"X(-?\d+\.?\d*)Y(-?\d+\.?\d*)$",l.strip())
        if m: hits.append((float(m.group(1)),float(m.group(2))))
    return hits
H={}
for f in ("Drill_PTH_Through.DRL","Drill_PTH_Through_Via.DRL","Drill_NPTH_Through.DRL"):
    H[f]=parse_drl(os.path.join(d,f)); print(f,len(H[f]))
targets={"U4.12":(59.563,56.0756),"RPD4.1":(66.055,52.07),"RPD4.2":(68.055,52.07),"U5.12":(72.756,70.364),"U5.11":(73.406,70.364)}
for name,(x,y) in targets.items():
    print("==",name)
    for f,hs in H.items():
        for hx,hy in hs:
            dist=((hx-x)**2+(hy-y)**2)**0.5
            if dist<1.2: print("  ",f,round(hx,3),round(hy,3),"dist=%.2f mm"%dist)
# aperture defs in GTL
raw=open(os.path.join(d,"Gerber_TopLayer.GTL"),encoding="utf-8").read()
for k in ("44","47","43","40","22","14"):
    for m in re.findall(r"%ADD"+k+r"[^*]*\*%",raw): print("AP",m)
