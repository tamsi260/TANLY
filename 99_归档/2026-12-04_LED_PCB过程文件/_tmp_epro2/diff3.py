import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
def load(p):
    recs=[]; bad=0
    for i,l in enumerate(open(p,encoding="utf-8-sig")):
        if not l.strip(): continue
        h,b=l.split("||",1)
        bt=b.rstrip("|\r\n ")
        try: recs.append((json.loads(h),json.loads(bt)))
        except Exception as e:
            bad+=1
            if bad<3: print("BAD line",i,repr(l[:120]),e)
    print("bad",bad)
    return recs
O=load("x/"+chr(76)+chr(69)+chr(68)+"\u9a71\u52a8\u677f.epru")
N=load("LED\u9a71\u52a8\u677f_fixed.epru")
print("records orig/new",len(O),len(N))
oid={h["id"]:b for h,b in O}; nid={h["id"]:b for h,b in N}
print("missing",len(set(oid)-set(nid)),"added",len(set(nid)-set(oid)))
print("e21da1 present in new:", "e21da1fc84deb409" in nid)
print("via68 present:", any(h.get("type")=="VIA" and abs(b["centerX"]-2389.64)<0.5 and abs(b["centerY"]-1948.7)<0.5 for h,b in N))
print("angles changed:",[(h["id"],oid[h["id"]].get("angle"),b.get("angle")) for h,b in N if h.get("type")=="COMPONENT" and h["id"] in oid and oid[h["id"]].get("angle")!=b.get("angle")][:4])
w=collections.Counter(b.get("width") for h,b in N if h.get("type")=="LINE" and "startY" in b); print("widths",dict(sorted(w.items(),key=lambda x:-x[1])))
print("padnet changed:",len([1 for h,b in N if h.get("type")=="PAD_NET" and h["id"] in oid and oid[h["id"]].get("padNet")!=b.get("padNet")]))
print("STRING new:",len([1 for h,b in N if h.get("type")=="STRING"]))
