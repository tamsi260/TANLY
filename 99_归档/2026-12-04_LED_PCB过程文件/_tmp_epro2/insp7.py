import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
raw=open(p,encoding="utf-8-sig").read()
lines=raw.split("\n")
# find lines that contain netName and startX
c=0
for i,l in enumerate(lines):
    if "startX" in l and "netName" in l:
        print("--- line",i,"len",len(l))
        print(l[:400])
        c+=1
        if c>=3: break
print("total lines",len(lines))
print("bytes",len(raw))
# check a line without || containing startX
c=0
for i,l in enumerate(lines):
    if "startX" in l and "||" not in l:
        print("NOBAR line",i, repr(l[:200])); c+=1
        if c>=3: break
