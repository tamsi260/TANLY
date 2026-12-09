import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
raw = open(p, encoding="utf-8-sig").read()
recs = []
for line in raw.split("\n"):
    line = line.strip()
    if not line:
        continue
    parts = line.split("||")
    try:
        d = json.loads(parts[0])
        b = json.loads(parts[1]) if len(parts) > 1 else {}
    except Exception:
        continue
    recs.append((d, b))
# find dochead for FOOTPRINT uuid 35bb52f6a121461e
start = None
for i, (d, b) in enumerate(recs):
    if d.get("type") == "DOCHEAD" and b.get("uuid") == "35bb52f6a121461e":
        start = i
        print("footprint doc at", i, b.get("docType"))
        break
print("start", start)
cnt = 0
for j in range(start + 1, len(recs)):
    d, b = recs[j]
    t = d.get("type")
    if t == "DOCHEAD":
        break
    if t == "PAD":
        cnt += 1
        if cnt <= 12:
            print(json.dumps(d, ensure_ascii=False))
    if t == "COMPONENT":
        print("COMP", json.dumps(d, ensure_ascii=False)[:400])
print("pads", cnt)
