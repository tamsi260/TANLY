import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
heads = []
for i, line in enumerate(lines):
    if line.startswith('{"type":"DOCHEAD"'):
        b = json.loads(line.split("||")[1].rstrip("|"))
        heads.append((i, b["docType"], b["uuid"]))

def recs(i, end):
    out = []
    for j in range(i + 1, end):
        s = lines[j]
        if '"ticket"' in s and "||" in s:
            t = s.split("||")[0]
            try:
                h = json.loads(t)
            except Exception:
                continue
            try:
                b = json.loads(s.split("||")[1].rstrip("|"))
            except Exception:
                continue
            out.append((h.get("type"), b))
    return out

print("=== docType counts")
from collections import Counter
print(Counter(t for _, t, _ in heads))

for k, (i, t, u) in enumerate(heads):
    if t not in ("SYMBOL", "DEVICE"):
        continue
    end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    title = None
    pins = []
    devpads = []
    for ty, b in recs(i, end):
        if ty == "META":
            title = b.get("title")
        if ty == "PIN":
            pins.append((b.get("pinNumber"), b.get("pinName")))
        if ty == "PAD":
            devpads.append((b.get("num"), b.get("padNumber"), b.get("padName"), b.get("pinNumber")))
    print("===", t, u, title)
    if pins:
        print("   pins:", pins)
    if devpads:
        print("   pads:", devpads[:10])
    if not pins and not devpads:
        print("   keys:", list(recs(i, end))[:3])
