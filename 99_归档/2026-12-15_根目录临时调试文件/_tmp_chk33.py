import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
pg=None; page=None
targets={"d489322bccc8857a"}
for ln,l in enumerate(open(p,encoding="utf-8-sig"),1):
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
    if page!="81f817f4de4c638f": continue
    if h.get("type")=="WIRE" and h.get("id") in targets:
        print(ln,"WIRE",h.get("id"))
    if h.get("type")=="LINE" and isinstance(bd,dict) and bd.get("lineGroup") in targets:
        print(ln,"LINE",bd)
    if h.get("type")=="ATTR" and isinstance(bd,dict) and (bd.get("parentId") in targets or (bd.get("key")=="NET" and 900<= (bd.get("x") or 0) <=960 and -175<=(bd.get("y") or 0)<=-145)):
        print(ln,"ATTR",json.dumps({k:bd.get(k) for k in ("key","value","parentId","x","y")},ensure_ascii=False))
