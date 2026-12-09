import json,sys,math,random,string
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n")
DEL={"c7038d55511b08d3","9c1b24409cb612d4","483d95548ff13885","ff79cd2ee6b49ed5"}
out=[];n=0
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); hd=json.loads(h); bt=b.rstrip("|\r\n ")
    if hd.get("id") in DEL: n+=1; continue
    bd=json.loads(bt); ch=False
    if hd.get("type")=="VIA" and bd.get("viaDiameter")==24 and bd.get("holeDiameter")==12:
        bd["viaDiameter"]=18; bd["holeDiameter"]=10; ch=True
    elif hd.get("type")=="VIA" and abs(bd["centerX"]-2400)<0.5 and abs(bd["centerY"]-1724.4)<0.5 and bd.get("netName")=="V_COM":
        n+=1; continue
    elif hd.get("id") in ("361dedfdbcf705d1","022056a18c804ef7"):
        if hd["id"]=="361dedfdbcf705d1": bd["endX"]=2330.0; bd["endY"]=1740.0
        else: bd["startX"]=2330.0; bd["startY"]=1740.0
        ch=True
    elif hd.get("id")=="c6e2869c849cd940" or (hd.get("type")=="VIA" and abs(bd.get("centerX",0)-2360)<0.5 and abs(bd.get("centerY",0)-1760)<0.5):
        bd["centerX"]=2330.0; bd["centerY"]=1740.0; ch=True
    out.append(h+"||"+json.dumps(bd,separators=(",",":"),ensure_ascii=False)+"|" if ch else l)
# 新增 3 段 V_COM 顶层
tk=6100
def newline(net,layer,x1,y1,x2,y2,w):
    global tk; tk+=1
    rid="".join(random.choice("0123456789abcdef") for _ in range(16))
    body={"partitionId":"","groupId":0,"netName":net,"layerId":layer,"startX":x1,"startY":y1,"endX":x2,"endY":y2,"width":w,"locked":False,"zIndex":-1}
    return '{"type":"LINE","ticket":%d,"id":"%s"}||%s|'%(tk,rid,json.dumps(body,separators=(",",":"),ensure_ascii=False))
segs=[(2400,1724.4,2400,1763.8),(2400,1763.8,2354,1763.8),(2354,1763.8,2282.71,1882.9)]
for s in segs: out.append(newline("V_COM",1,s[0],s[1],s[2],s[3],15))
open(P,"w",encoding="utf-8").write("\n".join(out))
print("deleted",n,"added",len(segs))
