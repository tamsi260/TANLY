import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
for fn in ("Gerber_TopLayer.GTL","Gerber_BottomLayer.GBL"):
    L=open(d+"\\"+fn,encoding="utf-8").read().splitlines()
    print("==",fn)
    inreg=False
    for i,l in enumerate(L):
        if l=="G36*": inreg=True; print("region start line",i)
        if l=="G37*":
            inreg=False; print("region end line",i)
        if inreg and ("X" in l and "Y" in l):
            pass
    # collect coords per region
    regs=[]; cur=None; inreg=False
    for l in L:
        if l=="G36*": cur=[]; inreg=True; continue
        if l=="G37*": regs.append(cur); inreg=False; continue
        if inreg:
            m=re.findall(r"X(-?\d+)Y(-?\d+)",l)
            for x,y in m: cur.append((int(x)/1e5,int(y)/1e5))
    for k,r in enumerate(regs):
        xs=[p[0] for p in r]; ys=[p[1] for p in r]
        print(" region",k,"pts",len(r),"bbox",(round(min(xs),2),round(min(ys),2)),(round(max(xs),2),round(max(ys),2)), "area~",round((max(xs)-min(xs))*(max(ys)-min(ys)),1))
