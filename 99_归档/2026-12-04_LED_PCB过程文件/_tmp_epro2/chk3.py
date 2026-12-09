import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
c=collections.Counter(); n=0
for l in open("LED驱动板_fixed.epru",encoding="utf-8-sig"):
    if '"type":"VIA"' not in l: continue
    h,b=l.split("||",1); bd=json.loads(b.rstrip("|\r\n "))
    c[(bd["holeDiameter"],bd["viaDiameter"])]+=1; n+=1
print("epru vias",n,dict(c))
c2=collections.Counter()
for l in open("LED驱动板_fixed.epru",encoding="utf-8-sig"):
    if '"type":"LINE"' not in l: continue
    h,b=l.split("||",1); bd=json.loads(b.rstrip("|\r\n "))
    c2[bd["width"]]+=1
print("line widths",dict(sorted(c2.items())))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
vc=collections.Counter((v["hd"],v["od"]) for v in D["vias"]); print("dump vias",len(D["vias"]),dict(vc))
print("has via at 2389.64,1948.7 ?", any(abs(v["x"]-2389.64)<1 and abs(v["y"]-1948.7)<1 for v in D["vias"]))
print("line e21da1 present?", any(l["id"]=="e21da1fc84deb409" for l in D["lines"]))
