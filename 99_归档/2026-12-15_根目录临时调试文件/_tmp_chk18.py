import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
lines=open(p,encoding="utf-8-sig").read().split("\n")
# find component with id 5302d6dd8a7211ec
idc="5302d6dd8a7211ec"
recs=[]
for ln,l in enumerate(lines,1):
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
    recs.append((ln,h,bd))
for idx,(ln,h,bd) in enumerate(recs):
    if h.get("id")==idc and h.get("type")=="COMPONENT":
        print("COMP at line",ln, json.dumps(bd,ensure_ascii=False)[:400])
        # following ATTRs with parentId == idc
        for ln2,h2,bd2 in recs[idx:idx+80]:
            if h2.get("type")=="ATTR" and isinstance(bd2,dict) and bd2.get("parentId")==idc:
                print("  ATTR", bd2.get("key"), "=", bd2.get("value"))
        break
