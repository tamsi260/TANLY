import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
n = 0
for j in range(125, 173):
    if '"type":"PAD"' in lines[j]:
        n += 1
        if n <= 3:
            print(repr(lines[j][:900]))
print("total PAD lines", n)
