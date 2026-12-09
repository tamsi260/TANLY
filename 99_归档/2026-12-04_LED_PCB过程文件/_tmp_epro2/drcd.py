import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("drc_raw.json",encoding="utf-8-sig"))
def leaves(node,out):
    if isinstance(node.get("list"),list):
        for x in node["list"]: leaves(x,out)
    else: out.append(node)
g=[x for x in d["result"] if x["name"]=="Clearance Error"][0]
out=[]; leaves(g,out)
for n in out:
    ex=n.get("explanation") or {}
    p=ex.get("param") or {}
    o1=(n.get("obj1") or {}).get("suffix",""); o2=(n.get("obj2") or {}).get("suffix","")
    print(f'{p.get("minDistance"):>8} need {p.get("shouldBe"):>10} | {n.get("ruleName"):<20} | {n.get("errorObjType"):<22} | {o1} :: {o2}')
