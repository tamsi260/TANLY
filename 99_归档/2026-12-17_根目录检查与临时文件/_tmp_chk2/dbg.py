import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
D=None
def load(path):
    docs={}; cur=None
    for l in open(path,encoding="utf-8-sig"):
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
        if h.get("type")=="DOCHEAD": cur=(bd or {}).get("uuid"); docs[cur]={"head":bd,"recs":[]}; continue
        if cur: docs[cur]["recs"].append((h.get("type"),h,bd))
    return docs
D=load("LED驱动板-3_.epru")
ctrl=[u for u,d in D.items() if d["head"].get("docType")=="PCB" and sum(1 for t,h,bd in d["recs"] if t=="COMPONENT")>50][0]
recs=D[ctrl]["recs"]
n=0
for t,h,bd in recs:
    if t=="PAD_NET":
        print("PAD_NET hdr:",str(h)[:200]); print("  body:",str(bd)[:160]); n+=1
        if n>=3: break
print("total PAD_NET:",sum(1 for t,h,bd in recs if t=="PAD_NET"))
for t,h,bd in recs:
    if t=="COMPONENT":
        print("COMP hdr:",str(h)[:160]); print("  body keys:",list(bd)[:15] if isinstance(bd,dict) else bd); break
