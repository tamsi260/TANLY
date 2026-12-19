import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
# collect symbol docs (docType SYMBOL) and their PIN records
sym=None; cur=None; out=[]
for l in open(P,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        cur=(bd or {}); continue
    if not cur: continue
    if cur.get("docType")=="SYMBOL":
        if h.get("type")=="PIN" and isinstance(bd,dict):
            out.append((cur.get("uuid"),cur.get("name"),h.get("id"),bd.get("name"),bd.get("num"),bd.get("pinNumber")))
for r in out[:80]: print(r)
print("...total",len(out))
# search names containing diode
names={r[1] for r in out}
print([n for n in names if n and ("1N" in n or "D_" in n or "diode" in n.lower())][:30])
