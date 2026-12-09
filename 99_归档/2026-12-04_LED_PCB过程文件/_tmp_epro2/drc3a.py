import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
trk=[];via=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if hd.get("type")=="LINE" and "netName" in bd:
        trk.append((bd["startX"],bd["startY"],bd["endX"],bd["endY"],bd["width"]/2.0,bd["layerId"],bd["netName"],hd["id"]))
    elif hd.get("type")=="VIA":
        via.append((bd["centerX"],bd["centerY"],bd["viaDiameter"]/2.0,bd["netName"],hd["id"],bd["holeDiameter"]/2.0))
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
pads=[]
for c in D["comps"]:
    for p in c["pins"]:
        sh=p["shape"]; pads.append((p["x"],p["y"],sh[1]/2.0,sh[2]/2.0,p["rot"],p["layer"],p["net"],c["des"]+"."+p["num"]))
for p in D["standalonePads"]:
    if p.get("metal"): pads.append((p["x"],p["y"],p["shape"][1]/2.0,p["shape"][2]/2.0,p["rot"],p["layer"],p["net"],p["num"]))
print("trk",len(trk),"via",len(via),"pad",len(pads))
print([ (p[7],p[6]) for p in pads if p[7].startswith(("D14","D1."))])
