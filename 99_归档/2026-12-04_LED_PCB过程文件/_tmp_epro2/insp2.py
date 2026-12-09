import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def bh(l): return l.split("||",1)[0]
def bd(l): return json.loads(l.split("||",1)[1].rstrip("|"))
# find pcb section
start=None
for i,l in enumerate(lines):
    if l.startswith('{"type":"DOCHEAD"'):
        b=bd(l)
        if b["docType"]=="PCB": start=i
hon=[l for l in lines[start:start+300]]
for t in ["LINE","VIA","COMPONENT","PAD","STRING","POLY","POUR","NET"]:
    for l in hon:
        if '"type":"%s"'%t in l:
            print("==",t,"len",len(bd(l)))
            print(json.dumps(bd(l),ensure_ascii=False)[:700]); break
