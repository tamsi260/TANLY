import os,json,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
txt=open(p,encoding="utf-8-sig").read()
print("size", len(txt), "lines", txt.count("\n"))
# print lines containing VREF_4
for i,l in enumerate(txt.split("\n"),1):
    if "VREF_4" in l:
        print(i, l[:300])
