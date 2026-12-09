import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
DROP={"4cf69bf1a483d266","e9770cad10f3bc52"}
out=[];n=0
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): out.append(l); continue
    h=l.split("||",1)[0]
    try: hd=json.loads(h)
    except Exception: out.append(l); continue
    if hd.get("id") in DROP: n+=1; continue
    out.append(l)
open(P,"w",encoding="utf-8").write("\n".join(out))
print("dropped",n,"lines",len(out))
