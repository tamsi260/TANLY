import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
docs = []
for i, line in enumerate(lines):
    if line.startswith('{"type":"DOCHEAD"'):
        parts = line.split("||")
        body = parts[1].rstrip("|")
        docs.append((i, json.loads(body)))
# connector footprint doc: uuid 35bb52f6a121461e at line 124, next DOCHEAD at 173
start = 124
pads = []
for j in range(start + 1, 173):
    line = lines[j]
    parts = line.split("||")
    head = json.loads(parts[0].rstrip("|"))
    if head.get("type") == "PAD":
        body = json.loads(parts[1].rstrip("|"))
        pads.append((head, body))
print("pads", len(pads))
for h, b in pads:
    print(h.get("id"), "| x", b.get("x"), "y", b.get("y"), "| shape", b.get("shape"), "| rot", b.get("rotation"), "| layer", b.get("layerId"), "| net", b.get("net"), "| hole", b.get("hole"))
