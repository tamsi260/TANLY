import sys
sys.stdout.reconfigure(encoding="utf-8")
d=r"E:\比赛\挑战杯\_tmp_chk\gerber2"
L=open(d+r"\Gerber_TopLayer.GTL",encoding="utf-8").read().splitlines()
for a,b in ((1810,1830),(2038,2062),(1840,1860)):
    print("== lines",a,b)
    for i in range(a,b):
        print(i,L[i])
