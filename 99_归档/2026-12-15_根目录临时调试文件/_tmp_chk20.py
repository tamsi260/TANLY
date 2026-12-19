import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; secs=collections.defaultdict(list)
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        page=(bd or {}).get("uuid"); continue
    secs[page].append((h,bd))
recs=secs["afcae1af20734edd"]
pins={h.get("id"):bd for h,bd in recs if h.get("type")=="PIN"}
keys=collections.Counter()
for h,bd in recs:
    if h.get("type")=="ATTR" and isinstance(bd,dict):
        keys[bd.get("key")]+=1
        if bd.get("parentId") in pins:
            print("PINATTR", bd.get("parentId"), bd.get("key"), "=", bd.get("value"))
print(keys.most_common(15))
