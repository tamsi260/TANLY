import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
for j, line in enumerate(lines):
    if '"type":"PAD"' in line and '"num":"8"' in line:
        print("line", j, line[:700])
        print()
