import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
gtl=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read()
gbl=open(d+r"\Gerber_BottomLayer.GBL",encoding="utf-8").read()
print("GTL head:"); print("\n".join(gtl.splitlines()[:20]))
print("apertures:",re.findall(r"%ADD[^\n]+",gtl)[:10])
pts={"U4.12":(2345,2207.7),"U4.12tap":(2345,2155),"RPD4.1":(2600.6,2050),"via_stub":(2615,2150),
"U5.12":(2864.4,2770.2),"U5.11":(2890,2770.2),"CUT_A":(2877.2,2770.2),"CUT_B":(2857.2,2815.0),
"CUT_C":(2450,2130),"CUT_D":(2600.6,2100),(0,0):(0,0)}
def fmt(x,y): return "X%.0fY%.0f"%(x*0.0254*1e5,y*0.0254*1e5)
for n,(x,y) in pts.items():
    k=fmt(x,y)
    print(n,k,"GTL:",k in gtl,"GBL:",k in gbl)
# find all y=54.102 (2130 mil) top draws
for line in gtl.splitlines():
    if "Y5410200" in line:
        print("GTL@Y2130:",line)
