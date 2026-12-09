import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
def near(a,b,t=3): return abs(a-b)<=t
seg=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="LINE": continue
    bd=json.loads(b.rstrip("|\r\n "))
    if "netName" not in bd: continue
    seg.append((hd["id"],bd["netName"],bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]))
for pt in [(2346,1898),(2359.32,1903.72),(2360,1760),(2361.77,1722.4)]:
    print("== endpoints at",pt)
    for s in seg:
        if (near(s[3],pt[0]) and near(s[4],pt[1])) or (near(s[5],pt[0]) and near(s[6],pt[1])):
            print("   ",s)
