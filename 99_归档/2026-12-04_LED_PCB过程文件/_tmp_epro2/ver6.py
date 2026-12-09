import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
vs=collections.Counter(); ws=collections.Counter(); key={}
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); bd=json.loads(b.rstrip("|\r\n ")); hd=json.loads(h)
    if hd.get("type")=="VIA": vs[(bd["holeDiameter"],bd["viaDiameter"])]+=1
    if hd.get("type")=="LINE" and "startY" in bd and "netName" in bd:
        ws[bd.get("width")]+=1
        if hd["id"] in ("f929abf42eb6e024","e9770cad10f3bc52","3e4868b1bb7be566","4cf69bf1a483d266","e21da1fc84deb409"):
            key[hd["id"]]=(bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"],bd["netName"])
print("vias",dict(vs)); print("widths",dict(ws))
for k,v in key.items(): print(k,v)
