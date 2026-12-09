import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
out=[]
for l in open(P,encoding="utf-8-sig").read().split("\n"):
    if not l.strip(): out.append(l); continue
    t=l.rstrip("\r\n"); i=t.find("||")
    if i<0: out.append(l); continue
    try: hd=json.loads(t[:i])
    except Exception: out.append(l); continue
    b=t[i+2:]
    while b and b[-1] in "| \r\n": b=b[:-1]
    try: bd=json.loads(b)
    except Exception: out.append(l); continue
    if hd.get("type")=="LINE" and hd.get("id")=="b43e6f75f22c96e2":
        bd["width"]=7.2
        l='{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(hd["ticket"],hd["id"],json.dumps(bd,separators=(",",":"),ensure_ascii=False))
    out.append(l)
open(P,"w",encoding="utf-8").write("\n".join(out)); print("ok")
