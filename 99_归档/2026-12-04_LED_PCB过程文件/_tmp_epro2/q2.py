import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
ids={"f929abf42eb6e024","3e4868b1bb7be566","0c8fa5768a442109","1837c3a5c7a55d00","1a4903ca4281e6f4","6afb330821e49300","70b1e11e708af043","a8f152e35a294084","b43e6f75f22c96e2"}
def near(pt,tol=2.0):
    out=[]
    for v in D["vias"]:
        if abs(v["x"]-pt[0])<=tol and abs(v["y"]-pt[1])<=tol: out.append(("via",v["net"],v["x"],v["y"],v["hole"],v["pad"]))
    for c in D["comps"]:
        for p in c["pins"]:
            if abs(p["x"]-pt[0])<=25 and abs(p["y"]-pt[1])<=25: out.append(("pin",c["des"],p["num"],p["net"],p["x"],p["y"]))
    return out
for l in D["lines"]:
    if l["id"] not in ids: continue
    print("==",l["id"],l["net"],"layer",l["layer"],"w",l["w"],(l["x1"],l["y1"]),(l["x2"],l["y2"]))
    for pt in [(l["x1"],l["y1"]),(l["x2"],l["y2"])]:
        print("   end",pt,near(pt))
    # other segments sharing endpoints
    for m in D["lines"]:
        if m["id"]==l["id"]: continue
        for pt in [(l["x1"],l["y1"]),(l["x2"],l["y2"])]:
            for q in [(m["x1"],m["y1"]),(m["x2"],m["y2"])]:
                if abs(pt[0]-q[0])<1.5 and abs(pt[1]-q[1])<1.5:
                    print("   shares",pt,"with",m["id"],m["net"],"layer",m["layer"],"w",m["w"],"other",(m["x1"],m["y1"]) if (m["x1"],m["y1"])!=q else (m["x2"],m["y2"]))
