import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
s = open(p, encoding="utf-8-sig").read()

dec = json.JSONDecoder()
recs = []
i = 0
n = len(s)
while i < n:
    if s[i] == "{":
        try:
            obj, end = dec.raw_decode(s, i)
        except Exception:
            i += 1
            continue
        recs.append(obj)
        i = end
    else:
        i += 1

pairs = []
hdr = None
for r in recs:
    if "type" in r and ("ticket" in r or r["type"] == "DOCHEAD"):
        hdr = r
        pairs.append([r["type"], r.get("id"), None])
    else:
        if pairs and pairs[-1][2] is None:
            pairs[-1][2] = r
from collections import Counter
print(Counter(t for t, _, _ in pairs))
json.dump(pairs, open(r"E:\比赛\挑战杯\_tmp_epro2\recs.json", "w", encoding="utf-8"), ensure_ascii=False)

# symbol pin attrs
for t, pid, b in pairs:
    pass
# group by symbol: DOCHEAD changes symbol scope -> use uuid order; simpler: collect per symbol via ATTR parentId + PIN ids sequentially
syms = {}
cur_sym = None
for t, pid, b in pairs:
    if t == "DOCHEAD":
        cur_sym = b.get("uuid")
        syms[cur_sym] = {"title": None, "pins": {}, "attrs": []}
    elif cur_sym is not None:
        if t == "META":
            syms[cur_sym]["title"] = b.get("title")
        elif t == "PIN":
            syms[cur_sym]["pins"][pid] = b
        elif t == "ATTR":
            syms[cur_sym]["attrs"].append(b)
out = []
for u, d in syms.items():
    if not d["pins"]:
        continue
    out.append("%s %s" % (u, d["title"]))
    pm = {}
    for a in d["attrs"]:
        par = a.get("parentId")
        if par in d["pins"] and a.get("key") in ("Pin Name", "Pin Number"):
            pm.setdefault(par, {})[a["key"]] = a.get("value")
    for pid in d["pins"]:
        m = pm.get(pid, {})
        out.append("    pin=%s num=%r name=%r" % (pid, m.get("Pin Number"), m.get("Pin Name")))
open(r"E:\比赛\挑战杯\_tmp_epro2\pins4.txt", "w", encoding="utf-8").write("\n".join(out))
print("written", len(out))
