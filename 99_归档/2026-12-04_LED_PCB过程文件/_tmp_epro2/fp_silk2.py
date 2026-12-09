import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
s=open(p,encoding="utf-8-sig").read()
dec=json.JSONDecoder(); recs=[]; i=0; n=len(s)
while i<n:
    if s[i]=="{":
        try:
            o,e=dec.raw_decode(s,i); recs.append(o); i=e; continue
        except Exception: pass
    i+=1
cur=None; buf=[]
for o in recs:
    if o.get("type")=="DOCHEAD":
        if cur and cur.get("uuid","").startswith("f9f92af3"):
            for r in buf: print(json.dumps(r,ensure_ascii=False)[:260])
        cur=o; buf=[]
    else: buf.append(o)
