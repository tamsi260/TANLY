import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
def txt(n): return open(d+"\\"+n,encoding="utf-8",errors="ignore").read()
gtl=txt("Gerber_TopLayer.GTL"); gbl=txt("Gerber_BottomLayer.GBL")
for name,g in (("GTL",gtl),("GBL",gbl)):
    apert=re.findall(r"%ADD(\\d+)([A-Z]),([0-9.]+)\\*%",g)
    print(name,"apertures:",len(apert), "regions G36:",g.count("G36"),"G37:",g.count("G37"))
    print(" size",len(g),"flash D03",g.count("D03"),"draw D01",g.count("D01"))
def has(g,x,y,tol=20):
    return ("X%dY%d"%(round(x*1e4),round(y*1e4))) in g
pts={"U4.12":(2345,2207.7),"U4.12tap":(2345,2155),"RPD4.1":(2600.6,2050),"via_stub":(2615,2150),
"U5.12":(2864.4,2770.2),"U5.11":(2890,2770.2),"CUT_A":(2877.2,2770.2),"CUT_B":(2857.2,2815.0),
"CUT_C":(2450,2130),"CUT_D":(2600.6,2100),"U4.12cm":(2370,2130),"RPD4cm":(2600.6,2130)}
for n,(x,y) in pts.items():
    X,Y=x*0.0254*10000,y*0.0254*10000
    print(n, "%.4f,%.4f"%(x*0.0254,y*0.0254), "GTL:",("X%dY%d"%(round(X),round(Y))) in gtl, "GBL:",("X%dY%d"%(round(X),round(Y))) in gbl)
# count drill hits
dr=open(d+r"\Drill_PTH_Through_Via.DRL",encoding="utf-8",errors="ignore").read()
print("via drill hits:",len(re.findall(r"^X[-0-9.]+Y[-0-9.]+$",dr,re.M)))
dr2=open(d+r"\Drill_PTH_Through.DRL",encoding="utf-8",errors="ignore").read()
print("PTH hits:",len(re.findall(r"^X[-0-9.]+Y[-0-9.]+$",dr2,re.M)))
dr3=open(d+r"\Drill_NPTH_Through.DRL",encoding="utf-8",errors="ignore").read()
print("NPTH hits:",len(re.findall(r"^X[-0-9.]+Y[-0-9.]+$",dr3,re.M)))

