import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def bd(l): return json.loads(l.split("||",1)[1].rstrip("|"))
want={"LINE":2,"TEXT":2,"PAD":1}
for l in lines:
    t=json.loads(l.split("||",1)[0]).get("type")
    if t in want and want[t]>0:
        want[t]-=1
        print("=== ",t, l.split("||",1)[0])
        print(json.dumps(bd(l),ensure_ascii=False)[:600])
