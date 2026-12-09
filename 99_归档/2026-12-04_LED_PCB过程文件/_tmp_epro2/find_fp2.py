import json, re
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
raw = open(p, encoding="utf-8-sig").read()
idx = [m.start() for m in re.finditer(r"WAFER|PH2\.0|PH2_0", raw)]
print("hits", len(idx))
seen=set()
for i in idx[:6]:
    seg = raw[max(0,i-300):i+300]
    print("-----")
    print(seg.replace("\\n"," ")[:600])
