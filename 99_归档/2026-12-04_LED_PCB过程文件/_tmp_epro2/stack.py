import json
p = r"E:\比赛\挑战杯\_tmp_epro2\x\LED驱动板.epru"
s = open(p, encoding="utf-8-sig").read()
dec = json.JSONDecoder()
recs = []
i = 0
while i < len(s):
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
for r in recs:
    if "type" in r and ("ticket" in r or r["type"] == "DOCHEAD"):
        pairs.append([r["type"], r.get("id"), None])
    elif pairs and pairs[-1][2] is None:
        pairs[-1][2] = r

out = []
for t, pid, b in pairs:
    if t == "LAYER_PHYS":
        out.append("PHYS %s" % json.dumps(b, ensure_ascii=False)[:300])
    if t == "RULE":
        out.append("RULE %s" % json.dumps(b, ensure_ascii=False)[:260])
    if t == "CONFIG":
        out.append("CONFIG %s" % json.dumps(b, ensure_ascii=False)[:1500])
    if t == "LAYER" and b and b.get("layerId") in (1, 2, 3, 11, 12, 13):
        out.append("LAYER %s" % json.dumps(b, ensure_ascii=False)[:200])
open(r"E:\比赛\挑战杯\_tmp_epro2\stack.txt", "w", encoding="utf-8").write("\n".join(out))
print(len(out))
