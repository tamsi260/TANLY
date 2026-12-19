import re,sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
gtl=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read().splitlines()
# find lines near y=70.36mm (Y7036308) and y=71.5 (Y7150xxx)
print("--- GTL lines with Y703 or X7275..")
for i,l in enumerate(gtl):
    if "Y7036" in l or "Y7150" in l:
        print(i,l)
print("--- GBL G36 regions")
gbl=open(d+r"\Gerber_BottomLayer.GBL",encoding="utf-8").read().splitlines()
for i,l in enumerate(gbl):
    if "G36" in l or "G37" in l:
        print(i,l)
