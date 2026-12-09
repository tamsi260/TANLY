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
    except Exception:
        continue
    recs.append(d)
print("records", len(recs))
for i, d in enumerate(recs):
    if d.get("type") == "DOCHEAD" and "PH2.0" in json.dumps(d, ensure_ascii=False):
        print(i, json.dumps(d, ensure_ascii=False)[:300])
        # print following records of this doc until next DOCHEAD
        for j in range(i + 1, min(i + 40, len(recs))):
            if recs[j].get("type") == "DOCHEAD":
                break
            if recs[j].get("type") in ("PAD", "FOOTPRINT", "PAD_NET"):
                print("   ", recs[j].get("type"), json.dumps(recs[j], ensure_ascii=False)[:260])
