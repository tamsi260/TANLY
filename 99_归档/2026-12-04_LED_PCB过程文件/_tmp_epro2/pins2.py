import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
lines = [l.strip() for l in open(p, encoding="utf-8-sig").read().split("\n") if l.strip()]
heads = []
for i, line in enumerate(lines):
    if line.startswith('{"type":"DOCHEAD"'):
        b = json.loads(line.split("||")[1].rstrip("|"))
        heads.append((i, b["docType"], b["uuid"]))

out = []
for k, (i, t, u) in enumerate(heads):
    if t != "SYMBOL":
        continue
    end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    title = None
    pins = []
    for j in range(i + 1, end):
        s = lines[j]
        if "||" not in s or '"ticket"' not in s:
            continue
        try:
            h = json.loads(s.split("||")[0])
            b = json.loads(s.split("||")[1].rstrip("|"))
        except Exception:
            continue
        if h.get("type") == "META":
            title = b.get("title")
        if h.get("type") == "PIN":
            pins.append((b.get("pinNumber"), b.get("pinName"), b.get("pinType")))
    out.append("%s %s -> %s" % (u, title, sorted([q for q in pins if q[0] is not None])))

# device attributes of interest
want = {"03810166d55a9db6", "0f3b7d3ed5f89f79", "b867812397c4cc5e", "a81b813d22ca151a",
        "9370b52cd8af8168", "e537f257e88b8dc1", "323cae9af5b1b988", "dd431704a50c6708"}
for k, (i, t, u) in enumerate(heads):
    if t != "DEVICE" or u not in want:
        continue
    end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
    for j in range(i + 1, end):
        s = lines[j]
        if '"type":"META"' not in s or "||" not in s:
            continue
        b = json.loads(s.split("||")[1].rstrip("|"))
        a = b.get("attributes", {})
        out.append("DEV %s | %s | FP=%s | DiodeConf=%r | Vf=%s | Designator=%s" % (
            u, a.get("Manufacturer Part"), a.get("Supplier Footprint"),
            a.get("Diode Configuration"), a.get("Voltage - Forward(Vf)"), a.get("Designator")))
        break

open(r"E:\比赛\挑战杯\_tmp_epro2\pins.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok", len(out))
