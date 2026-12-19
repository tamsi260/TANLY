import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
# map comp uuid -> designator + footprint from epru
names={}
p="LED驱动板-3.epru"
cur=None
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
    if h.get("type")=="COMPONENT" and isinstance(bd,dict):
        names[bd.get("id") or h.get("id")]=(bd.get("attrs") or {})
# simpler: use ATTR Designator parent
des={}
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
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key") in ("Designator","Name"):
        des.setdefault(bd.get("parentId"),{})[bd.get("key")]=bd.get("value")
G=json.load(open("lb3_geom.json",encoding="utf-8"))
by=collections.defaultdict(list); seen=set()
for q in G["pads"]:
    k=(q["comp"],q["num"])
    if k in seen: continue
    seen.add(k)
    d=(des.get(q["comp"],{}).get("Designator") or q["comp"][:6])
    by[q["net"]].append(f'{d}.{q["num"]}@{round(q["x"],1)}')
for n in sorted(by):
    print(f"{n:8s}: {' '.join(sorted(by[n]))}")
