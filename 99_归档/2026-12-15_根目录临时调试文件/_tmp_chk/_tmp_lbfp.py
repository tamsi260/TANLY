import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"; des={}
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
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="Designator":
        des.setdefault(bd.get("parentId"),{}).update(des.get(bd.get("parentId"),{}))
        des[bd.get("parentId")][bd.get("key")]=bd.get("value")
G=json.load(open("lb3_geom.json",encoding="utf-8"))
by=collections.defaultdict(list)
for q in G["pads"]:
    d=(des.get(q["comp"],{}).get("Designator") or q["comp"][:6])
    by[d].append(q)
for d in sorted(by, key=lambda s:(len(s),s)):
    q=by[d][0]
    print(f"{d:4s} {q['name'][:22]:24s} pad={q['w']}x{q['h']} ang={q['ang']} nets=" + ",".join(f"{x['num']}:{x['net']}" for x in sorted(by[d],key=lambda z:z['num'])))
