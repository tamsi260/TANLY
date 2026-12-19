import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
cur=None; n=0
for l in open(P,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    if h.get("type")=="DOCHEAD":
        j=t.find("||"); bd=json.loads(t[j+2:].rstrip("|"))
        cur=bd.get("uuid"); 
        if cur=="f9f92af3269aaba2": n=0
        if n>25 and cur=="f9f92af3269aaba2": break
        continue
    if cur=="f9f92af3269aaba2":
        n+=1
        if n<=25: print(h.get("type"), t[:230])
