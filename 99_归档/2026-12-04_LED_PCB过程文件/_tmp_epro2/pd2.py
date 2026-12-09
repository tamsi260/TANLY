import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("drc_raw.json",encoding="utf-8-sig"))
res=d["result"]
def leaves(node,path,out):
    if isinstance(node.get("list"),list):
        for x in node["list"]: leaves(x,path+[node.get("name")],out)
    else: out.append((path,node))
for g in res:
    out=[]; leaves(g,[],out)
    print("====",g["name"],len(out))
    for p,n in out[:6]:
        ex=n.get("explanation",{})
        print("  ",n.get("ruleName"),"|",n.get("errorObjType"),"|",ex.get("param") if ex else None)
        print("     obj1",n.get("obj1",{}).get("suffix"),"obj2",n.get("obj2",{}).get("suffix"),"layer",n.get("layer"))
