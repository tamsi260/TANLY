import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
def near(a,b,t=1.5): return abs(a-b)<=t
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")=="VIA" and near(bd["centerX"],2282.71,3) and near(bd["centerY"],1882.9,3):
        print("VIA at trunk pt",hd["id"],bd["netName"],bd["centerX"],bd["centerY"],bd["viaDiameter"])
    if hd.get("type")=="LINE" and "netName" in bd:
        for pt in [(2282.71,1882.9)]:
            if (near(bd["startX"],pt[0],2) and near(bd["startY"],pt[1],2)) or (near(bd["endX"],pt[0],2) and near(bd["endY"],pt[1],2)):
                print("SEG at trunk pt",hd["id"],bd["netName"],"L",bd["layerId"],bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"])
