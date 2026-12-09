import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
heads = []
for i, line in enumerate(lines):
    if line.startswith('{"type":"DOCHEAD"'):
        b = json.loads(line.split("||")[1].rstrip("|"))
        heads.append((i, b["docType"], b["uuid"]))
for k, (i, t, u) in enumerate(heads):
    if t != "FOOTPRINT":
        continue
    end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    pads = []
    title = None
    for j in range(i + 1, end):
        s = lines[j]
        if '"type":"META"' in s:
            b = json.loads(s.split("||")[1].rstrip("|"))
            title = b.get("title")
        if '"type":"PAD"' in s:
            b = json.loads(s.split("||")[1].rstrip("|"))
            dp = b.get("defaultPad") or {}
            pads.append((b.get("id"), b.get("num"), b.get("centerX"), b.get("centerY"),
                         dp.get("padType"), dp.get("width"), dp.get("height"), b.get("relativeAngle")))
    print("=== footprint", u, title)
    for q in pads:
        print("   ", q)
