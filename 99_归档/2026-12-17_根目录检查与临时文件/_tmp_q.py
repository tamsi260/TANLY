import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P=r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\LED驱动板-3.epru"
page=None; recs=[]
for l in open(P,encoding="utf-8-sig"):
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
    if h.get("type")=="DOCHEAD": page=(bd or {}).get("uuid"); continue
    if page=="000e899bbf339f4e": recs.append((h,bd))
# collect pad nets per footprint id -> list
from collections import defaultdict
pads=[]; padnet=defaultdict(dict)
for h,bd in recs:
    ty=h.get("type")
    if ty=="PAD": pads.append((h.get("id"),bd))
    elif ty=="PAD_NET":
        # header id contains footprint id and pad key?
        pass
# find PAD_NET records: structure
cnt=0
for h,bd in recs:
    if h.get("type")=="PAD_NET":
        s=json.dumps(h,ensure_ascii=False)+" "+json.dumps(bd,ensure_ascii=False)
        if "J_MCU" in s or True:
            pass
        cnt+=1
print("padnet count",cnt)
# print sample PAD_NET header & body
for h,bd in recs:
    if h.get("type")=="PAD_NET":
        print("HDR",json.dumps(h,ensure_ascii=False)[:300]); print("BODY",json.dumps(bd,ensure_ascii=False)[:300]); break
for h,bd in recs:
    if h.get("type")=="PAD":
        print("PADHDR",json.dumps(h,ensure_ascii=False)[:300]); print("PADBODY",json.dumps(bd,ensure_ascii=False)[:400]); break
