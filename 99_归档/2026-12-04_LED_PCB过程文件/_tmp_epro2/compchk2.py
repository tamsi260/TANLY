import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
rows=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if hd.get("type")=="COMPONENT" and "x" in bd and "attrs" in bd:
        a=bd["attrs"] or {}
        rows.append((a.get("Designator",""),round(bd["x"],1),round(bd["y"],1),bd.get("angle")))
for r in rows: print(r)
print("n",len(rows))
