import json,sys,random
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n")
out=[];moved=False
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n ")); ch=False
    if hd.get("type")=="VIA" and abs(bd.get("centerX",0)-2360)<0.5 and abs(bd.get("centerY",0)-1760)<0.5:
        bd["centerX"]=2330.0; bd["centerY"]=1740.0; ch=True; moved=True
    if hd.get("type")=="LINE" and abs(bd.get("startX",0)-2354)<0.5 and abs(bd.get("endY",0)-1882.9)<0.5:
        bd["endX"]=2340.0; bd["endY"]=1763.8; ch=True
    out.append(h+"||"+json.dumps(bd,separators=(",",":"),ensure_ascii=False)+"|" if ch else l)
tk=6200
def newline(x1,y1,x2,y2):
    global tk; tk+=1
    rid="".join(random.choice("0123456789abcdef") for _ in range(16))
    body={"partitionId":"","groupId":0,"netName":"V_COM","layerId":1,"startX":x1,"startY":y1,"endX":x2,"endY":y2,"width":15,"locked":False,"zIndex":-1}
    return '{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(tk,rid,json.dumps(body,separators=(",",":"),ensure_ascii=False))
out.append(newline(2340,1763.8,2340,1882.9))
out.append(newline(2340,1882.9,2282.71,1882.9))
open(P,"w",encoding="utf-8").write("\n".join(out))
print("via moved",moved)
