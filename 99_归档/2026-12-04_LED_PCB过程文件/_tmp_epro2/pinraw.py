import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
n = 0
for i, line in enumerate(lines):
    if '"type":"PIN"' in line and n < 2:
        n += 1
        print(line[:900]); print()
n = 0
for i, line in enumerate(lines):
    if '"type":"DEVICE"' in line and n < 3:
        n += 1
        print(line[:700]); print()
