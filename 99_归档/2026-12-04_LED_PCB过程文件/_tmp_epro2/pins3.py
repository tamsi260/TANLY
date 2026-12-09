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
    pins = {}
    attrs = []
    for j in range(i + 1, end):
        s = lines[j]
        if "||" not in s or '"ticket"' not in s:
            continue
        try:
            h = json.loads(s.split("||")[0])
            b = json.loads(s.split("||")[1].rstrip("|"))
        except Exception:
            continue
        ty = h.get("type")
        if ty == "META":
            title = b.get("title")
        elif ty == "PIN":
            pins[b.get("id")] = b
        elif ty == "ATTR":
            attrs.append(b)
    res = {}
    for a in attrs:
        pid = a.get("parentId")
        kk = a.get("key")
        if pid in pins and kk in ("Pin Name", "Pin Number", "Pin Type"):
            res.setdefault(pid, {})[kk] = a.get("value")
    lines_out = []
    for pid, d in res.items():
        lines_out.append("pin=%s num=%s name=%r type=%r" % (pid, d.get("Pin Number"), d.get("Pin Name"), d.get("Pin Type")))
    out.append("%s %s" % (u, title))
    for l in sorted(lines_out):
        out.append("    " + l)

open(r"E:\比赛\挑战杯\_tmp_epro2\pins3.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok", len(out))
