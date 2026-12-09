s=open("conn2.py",encoding="utf-8-sig").read()
s=s.replace('''print("net -> islands:")
for k in sorted(isl): print(" ",k,len(isl[k]))''','''print("net -> islands:")
for k in sorted(isl): print(" ",k,len(isl[k]))
from collections import defaultdict as dd
grp=dd(list)
for i,o in enumerate(objs):
    if o["net"] in ("CH4_N","V_COM"): grp[(o["net"],f(i))].append(o)
for (net,root),items in grp.items():
    print("==",net,root,len(items))
    for o in items[:12]:
        if o["k"]=="T": print("   T",(round(o["x1"],1),round(o["y1"],1)),(round(o["x2"],1),round(o["y2"],1)),"L%d"%o["lay"])
        else: print("  ",o["k"],(round(o["x"],1),round(o["y"],1)),o.get("tag",""))''')
open("conn3.py","w",encoding="utf-8").write(s)
