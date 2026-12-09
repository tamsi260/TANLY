import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
raw=open(r"x\LED驱动板.epru",encoding="utf-8-sig").read().split("\n")
print("lines",len(raw))
nob=[i for i,l in enumerate(raw) if l.strip() and "||" not in l]
print("no-bar nonempty:",len(nob)); print(nob[:5])
for i in nob[:3]: print(i,repr(raw[i][:300]))
print("--- line 1872 repr:",repr(raw[1872][:120]))
print("--- 1873:",repr(raw[1873][:80]))
