import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
def load(p):
    recs=[]
    for l in open(p,encoding="utf-8-sig"):
        if not l.strip(): continue
        h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
        try: hd=json.loads(h); bd=json.loads(bt)
        except Exception: continue
        recs.append((hd,bd))
    return recs
O=load("x/"+chr(76)+chr(69)+chr(68)+"\u9a71\u52a8\u677f.epru"); N=load("LED\u9a71\u52a8\u677f_fixed.epru")
oid={h["id"]:b for h,b in O if "id" in h}; nid={h["id"]:b for h,b in N if "id" in h}
print("ids orig/new",len(oid),len(nid),"missing",len(set(oid)-set(nid)),"added",len(set(nid)-set(oid)))
print("missing ids sample",list(set(oid)-set(nid))[:8])
print("e21da1 present in new:", "e21da1fc84deb409" in nid)
print("via68 still there:", any(h.get("type")=="VIA" and abs(b["centerX"]-2389.64)<0.5 and abs(b["centerY"]-1948.7)<0.5 for h,b in N))
ch=[(h["id"],oid[h["id"]].get("angle"),b.get("angle")) for h,b in N if h.get("type")=="COMPONENT" and h["id"] in oid and oid[h["id"]].get("angle")!=b.get("angle")]
print("angle changed",len(ch))
w=collections.Counter(b.get("width") for h,b in N if h.get("type")=="LINE" and "startY" in b); print("widths",dict(w))
print("padnet changed",len([1 for h,b in N if h.get("type")=="PAD_NET" and h["id"] in oid and oid[h["id"]].get("padNet")!=b.get("padNet")]))
print("STRING",len([1 for h,b in N if h.get("type")=="STRING"]))
print("VIA sizes",collections.Counter((b["holeDiameter"],b["viaDiameter"]) for h,b in N if h.get("type")=="VIA"))
