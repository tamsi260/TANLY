import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
# index of docheads
heads = []
for i, line in enumerate(lines):
    if line.startswith('{"type":"DOCHEAD"'):
        b = json.loads(line.split("||")[1].rstrip("|"))
        heads.append((i, b["docType"], b["uuid"]))
# find symbol docs and print PIN entries
for k, (i, t, u) in enumerate(heads):
    if t != "SYMBOL":
        continue
    end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    pins = []
    for j in range(i + 1, end):
        if '"type":"PIN"' in lines[j]:
            b = json.loads(lines[j].split("||")[1].rstrip("|"))
            pins.append((b.get("num"), b.get("name"), b.get("electricalType", b.get("type"))))
    if len(pins) == 3:
        print(u, pins)
