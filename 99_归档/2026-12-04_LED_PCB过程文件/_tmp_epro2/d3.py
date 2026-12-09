import json,sys,collections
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
    o1=(n.get("obj1") or {}).get("suffix",""); o2=(n.get("obj2") or {}).get("suffix","")
    print(f'{p.get("minDistance"):>7} {n.get("errorObjType"):<22} {o1} :: {o2}  L={n.get("layer")}')
