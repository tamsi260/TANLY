import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("drc_raw.json",encoding="utf-8-sig"))
res=d["result"]
print("top groups:",[(g["name"],len(g["list"])) for g in res])
cnt=collections.Counter(); rows=[]
def walk(node,path):
    if "list" in node and isinstance(node["list"],list):
        for x in node["list"]: walk(x,path+[node.get("name")])
    else:
        cnt[(path[-2] if len(path)>1 else "", path[-1], node.get("ruleName"))]+=1
        rows.append((path,node))
for g in res: walk(g,[])
for k,v in cnt.items(): print(v,k)
print("total",len(rows))
