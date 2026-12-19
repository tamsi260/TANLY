import sys,re
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
L=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read().splitlines()
idx=[i for i,l in enumerate(L) if "X7257" in l or "X726" in l or "X727" in l]
print(len(idx))
for i in idx[:60]:
    print(i,L[i])
