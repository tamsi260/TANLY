import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
def load(p):
    recs=[]
    for l in open(p,encoding="utf-8-sig"):
        if not l.strip(): continue
        h,b=l.split("||",1); hd=json.loads(h)
        recs.append((hd,json.loads(b.rstrip("|\r\n "))))
    return recs
O=load(r"x\LED驱动板.epru"); N=load("LED驱动板_fixed.epru")
print("records orig/new",len(O),len(N))
for name,f in [("via",lambda h,b:h.get("type")=="VIA"),("line",lambda h,b:h.get("type")=="LINE" and "startY" in b),
               ("string",lambda h,b:h.get("type")=="STRING"),("comp",lambda h,b:h.get("type")=="COMPONENT")]:
    print(name,"orig",len([1 for h,b in O if f(h,b)]),"new",len([1 for h,b in N if f(h,b)]))
oid={h["id"]:b for h,b in O}; nid={h["id"]:b for h,b in N}
print("ids missing in new",len(set(oid)-set(nid)),"added",len(set(nid)-set(oid)))
print("e21da1 in new", "e21da1fc84deb409" in nid)
print("via at 2389.64,1948.7 in new", any(h.get("type")=="VIA" and abs(b["centerX"]-2389.64)<0.5 and abs(b["centerY"]-1948.7)<0.5 for h,b in N))
als=[(h["id"],oid[h["id"]].get("angle"),b.get("angle")) for h,b in N if h.get("type")=="COMPONENT" and h["id"] in oid and oid[h["id"]].get("angle")!=b.get("angle")]
print("comp angle changed",len(als),als[:6])
w=collections.Counter(b["width"] for h,b in N if h.get("type")=="LINE" and "startY" in b)
print("widths",dict(sorted(w.items())))
pn=[(h["id"],oid[h["id"]].get("padNet"),b.get("padNet")) for h,b in N if h.get("type")=="PAD_NET" and h["id"] in oid and oid[h["id"]].get("padNet")!=b.get("padNet")]
print("padnet changed",len(pn),pn[:4])
