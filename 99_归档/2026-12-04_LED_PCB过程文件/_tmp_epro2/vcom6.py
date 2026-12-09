import json,sys,random
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
pts=[(2400.0,1724.4),(2326.0,1716.0),(2316.0,1722.0),(2290.0,1750.0),(2328.0,1820.0),(2326.0,1834.0),(2282.71,1882.9)]
lines=open(P,encoding="utf-8-sig").read().split("\n"); out=[];rem=0
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n "))
    if hd.get("type")=="LINE" and bd.get("netName")=="V_COM" and bd.get("layerId")==1:
        rem+=1; continue
    out.append(l)
tk=6300
for i in range(len(pts)-1):
    tk+=1
    rid="".join(random.choice("0123456789abcdef") for _ in range(16))
    body={"partitionId":"","groupId":0,"netName":"V_COM","layerId":2,"startX":pts[i][0],"startY":pts[i][1],"endX":pts[i+1][0],"endY":pts[i+1][1],"width":15,"locked":False,"zIndex":-1}
    out.append('{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(tk,rid,json.dumps(body,separators=(",",":"),ensure_ascii=False)))
open(P,"w",encoding="utf-8").write("\n".join(out))
print("removed",rem,"added",len(pts)-1)
