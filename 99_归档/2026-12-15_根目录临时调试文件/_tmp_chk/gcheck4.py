import sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
L=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read().splitlines()
print("lines with X72572:")
for l in L:
    if "X72572" in l: print(l)
print("--- GBL region 1 (small):")
g=open(d+r"\Gerber_BottomLayer.GBL",encoding="utf-8").read().splitlines()
for l in g[4844:4862]: print(l)
