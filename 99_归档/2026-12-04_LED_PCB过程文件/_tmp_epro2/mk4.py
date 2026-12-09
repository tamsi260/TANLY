s=open("drc3.py",encoding="utf-8-sig").read()
s=s.split("# 6 pad-pad")[0]
s+='''
print("total:",len(V))
from collections import Counter
print(Counter([v[1] for v in V]))
for v in sorted(V)[:45]: print(v)
'''
open("drc4.py","w",encoding="utf-8").write(s)
