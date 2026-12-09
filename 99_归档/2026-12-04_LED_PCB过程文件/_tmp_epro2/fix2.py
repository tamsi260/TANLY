import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
THIN={"0c8fa5768a442109","1837c3a5c7a55d00","1a4903ca4281e6f4","6afb330821e49300",
      "70b1e11e708af043","a8f152e35a294084","b43e6f75f22c96e2"}
for l in D["lines"]:
    if l["id"] in THIN: l["w"]=9
def setseg(i,x1,y1,x2,y2):
    for l in D["lines"]:
        if l["id"]==i: l.update(x1=x1,y1=y1,x2=x2,y2=y2); return True
    return False
print(setseg("f929abf42eb6e024",1909.54,1995.46,1956.2,2020))
print(setseg("e9770cad10f3bc52",1956.2,2020,1956.2,2043.8))
print(setseg("3e4868b1bb7be566",2162.28,1956.52,2346,1898))
print(setseg("4cf69bf1a483d266",2346,1898,2364.53,1925.84))
n=0
for v in D["vias"]:
    if abs(v["x"]-2359.32)<0.5 and abs(v["y"]-1903.72)<0.5:
        v["x"],v["y"]=2346,1898; n+=1
print("via moved",n)
for c in D["comps"]:
    if c["des"]=="J1":
        c["x"]-=55
        for p in c["pins"]:
            p["x"]-=55
        print("J1 ->",c["x"])
json.dump(D,open("full_dump_fixed.json","w",encoding="utf-8"),ensure_ascii=False)
print("saved")
