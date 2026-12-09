import json,sys
sys.stdout.reconfigure(encoding="utf-8")
raw=open(r"x\LED驱动板.epru",encoding="utf-8-sig").read()
dec=json.JSONDecoder(); i=0; n=len(raw); recs=[]
while i<n:
    while i<n and raw[i] in "| \r\n\t,": i+=1
    if i>=n: break
    try: obj,j=dec.raw_decode(raw,i)
    except Exception as e:
        i+=1; continue
    recs.append(obj); i=j
# find footprint doc f9f92af3
start=None
for k,o in enumerate(recs):
    if o.get("type")=="DOCHEAD" and o.get("uuid","").startswith("f9f92af3"):
        start=k
print("start",start, recs[start].get("docType"))
from collections import Counter
c=Counter(o.get("type") for o in recs[start:start+60])
print(c)
for o in recs[start:start+60]:
    t=o.get("type")
    if t in ("POLY","STRING","ARC","CIRCLE","RECT","PAD"):
        print(json.dumps(o,ensure_ascii=False)[:300])
