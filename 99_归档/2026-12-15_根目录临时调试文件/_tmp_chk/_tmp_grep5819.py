import json,sys,re
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
hits=[]
for n,l in enumerate(open(P,encoding="utf-8-sig")):
    if "1N5819" in l or "SOD-323" in l:
        hits.append((n+1,l.strip()[:300]))
print(len(hits))
for n,s in hits[:20]: print(n, s[:280])
