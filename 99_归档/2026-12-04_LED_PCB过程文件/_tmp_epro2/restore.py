import json,sys
sys.stdout.reconfigure(encoding="utf-8")
O="x/LED\u9a71\u52a8\u677f.epru"; P="LED\u9a71\u52a8\u677f_fixed.epru"
SKIP={"7a46b304ff5154c8","e21da1fc84deb409"}
add=[]
for l in open(O,encoding="utf-8-sig"):
    if not l.strip(): continue
    t=l.rstrip("\r\n")
    if not t.startswith("{"): continue
    i=t.find("||")
    if i<0: continue
    try: hd=json.loads(t[:i])
    except Exception: continue
    if hd.get("type")!="LINE": continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: continue
    if bd.get("netName")=="V_COM" and bd.get("layerId")==1 and hd["id"] not in SKIP:
        if hd["id"]=="e9770cad10f3bc52": bd["endY"]=2020.0
        if hd["id"]=="f929abf42eb6e024": bd["startY"]=2020.0
        add.append('{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(hd["ticket"],hd["id"],json.dumps(bd,separators=(",",":"),ensure_ascii=False)))
print("restoring",len(add))
lines=open(P,encoding="utf-8-sig").read().split("\n")
out=[l for l in lines]
out.extend(add)
open(P,"w",encoding="utf-8").write("\n".join(out))
