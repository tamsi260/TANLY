import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("drc2.json",encoding="utf-8-sig"))
g=[x for x in d if x["name"]=="Clearance Error"][0]
out=[]
def w(n):
    if isinstance(n.get("list"),list):
        for x in n["list"]: w(x)
    else: out.append(n)
w(g)
for n in out:
    ex=n.get("explanation") or {}; p=ex.get("param") or {}
    md=str(p.get("minDistance"))
    if md.startswith(("0","2","3","4")) and n.get("errorObjType")=="Track to Via":
        pos=(n.get("errData") or {}).get("position") or {}
        print(f'{md:>7} {(n.get("obj1") or {}).get("suffix",""):<22} :: {(n.get("obj2") or {}).get("suffix",""):<22} @({pos.get("x")},{pos.get("y")}) {n.get("layer")}')
