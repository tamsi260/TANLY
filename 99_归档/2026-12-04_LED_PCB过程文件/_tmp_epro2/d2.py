import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("drc2.json",encoding="utf-8-sig"))
tot=0
for g in d:
    leaves=[]
    def w(n):
        if isinstance(n.get("list"),list):
            for x in n["list"]: w(x)
        else: leaves.append(n)
    w(g)
    tot+=len(leaves)
    print("====",g["name"],len(leaves))
    c=collections.Counter((x.get("errorObjType"),x.get("ruleName")) for x in leaves)
    for k,v in c.most_common(): print("   ",k,v)
print("TOTAL",tot)
