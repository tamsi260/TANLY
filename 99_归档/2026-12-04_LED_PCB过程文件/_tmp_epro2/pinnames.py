import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
# find the symbol doc containing partId L1C1-RYL1000000000.1 and print its ATTR/PIN records
start = None
for i, line in enumerate(lines):
    if '"partId":"L1C1-RYL1000000000.1"' in line:
        start = i
        break
print("first partId line", start)
for j in range(max(0, start - 30), start + 40):
    line = lines[j]
    if any(k in line for k in ['"type":"PIN"', '"type":"ATTR"', '"type":"DOCHEAD"', '"type":"PART"']):
        print(j, line[:320])
