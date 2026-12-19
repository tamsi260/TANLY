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
recs=secs["000e899bbf339f4e"]
for h,bd in recs:
    if h.get("type")=="PAD":
        print("PAD", json.dumps(h,ensure_ascii=False), json.dumps(bd,ensure_ascii=False)[:300])
    if h.get("type")=="COMPONENT":
        pass
# component ids
compids={h.get("id") for h,bd in recs if h.get("type")=="COMPONENT"}
print("ncomp", len(compids))
# group PAD_NET by 2nd id element
groups=collections.defaultdict(list)
for h,bd in recs:
    if h.get("type")=="PAD_NET":
        hid=h.get("id")
        try: arr=json.loads(hid)
        except Exception: arr=[]
        # arr ["PAD_NET", x, y, z]
        groups[arr[1] if len(arr)>1 else "?"].append((arr[2:], bd.get("padNet")))
print("padnet groups", len(groups), "is subset of compids:", set(groups)<=compids)
for k in list(groups)[:3]: print(k, groups[k])
