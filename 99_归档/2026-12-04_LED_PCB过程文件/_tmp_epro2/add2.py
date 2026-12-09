import json,sys,random
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
add=[]
def mk(net,lay,x1,y1,x2,y2,w,tk,rid):
    body={"partitionId":"","groupId":0,"netName":net,"layerId":lay,"startX":x1,"startY":y1,"endX":x2,"endY":y2,"width":w,"locked":False,"zIndex":-1}
    return '{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(tk,rid,json.dumps(body,separators=(",",":"),ensure_ascii=False))
add.append(mk("V_COM",2,2304.0,1964.9,2304.0,1998.0,15,7001,"ff79cd2ee6b49ed5"))
add.append(mk("CH4_N",2,2346.0,1898.0,2364.5,1925.8,11,7002,"4cf69bf1a483d266"))
lines=open(P,encoding="utf-8-sig").read().split("\n")
lines.extend(add)
open(P,"w",encoding="utf-8").write("\n".join(lines)); print("added",len(add))
