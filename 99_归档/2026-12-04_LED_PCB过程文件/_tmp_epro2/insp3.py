import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def bd(l): return json.loads(l.split("||",1)[1].rstrip("|"))
start=None
for i,l in enumerate(lines):
    if l.startswith('{"type":"DOCHEAD"'):
        if bd(l)["docType"]=="PCB": start=i
seg=lines[start:]
# find next DOCHEAD
end=len(seg)
for j,l in enumerate(seg[1:],1):
    if l.startswith('{"type":"DOCHEAD"'): end=j; break
seg=seg[:end]
print("lines in pcb",len(seg))
for l in seg[:40]:
    print(l[:120].replace("\n"," "))
