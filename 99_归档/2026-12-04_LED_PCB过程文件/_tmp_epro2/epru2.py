import json,sys,math,random
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n")
recs=[]
for i,l in enumerate(lines):
    if not l.strip(): recs.append(None); continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
    recs.append([json.loads(h),json.loads(bt) if bt not in ("","|") else {}])
byid={r[0]["id"]:r for r in recs if r and "id" in r[0]}
THIN={"0c8fa5768a442109","1837c3a5c7a55d00","1a4903ca4281e6f4","6afb330821e49300",
      "70b1e11e708af043","a8f152e35a294084","b43e6f75f22c96e2"}
n=0
for i in THIN:
    if i not in byid: print("MISS thin",i); continue
    byid[i][1]["width"]=9; n+=1
def setseg(i,x1,y1,x2,y2):
    r=byid.get(i)
    if not r: print("MISS",i); return
    b=r[1]; b["startX"],b["startY"],b["endX"],b["endY"]=x1,y1,x2,y2
setseg("f929abf42eb6e024",1909.54,1995.46,1956.2,2020)
setseg("e9770cad10f3bc52",1956.2,2020,1956.2,2043.8)
setseg("3e4868b1bb7be566",2162.28,1956.52,2346,1898)
setseg("4cf69bf1a483d266",2346,1898,2364.53,1925.84)
nv=0
for r in recs:
    if not r or r[0]["type"]!="VIA": continue
    b=r[1]
    if abs(b["centerX"]-2359.32)<0.5 and abs(b["centerY"]-1903.72)<0.5:
        b["centerX"],b["centerY"]=2346,1898; nv+=1
print("thin",n,"vias",nv)
# silk designators
silk=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
newid=lambda: "%016x"%random.getrandbits(64)
tick=6100; add=[]
for c in silk["comps"]:
    if c["des"]=="J1":
        pos=(2590,1930)
    else:
        a=math.atan2(c["y"]-2000,c["x"]-2000)
        pos=(2000+300*math.cos(a),2000+300*math.sin(a))
    body={"partitionId":"","groupId":0,"layerId":3,"x":round(pos[0],2),"y":round(pos[1],2),
          "text":c["des"],"fontFamily":"default","fontSize":18,"strokeWidth":3,"bold":0,"italic":0,
          "origin":"LEFT_BOTTOM","angle":0,"reverse":False,"expansion":0,"mirror":False,
          "locked":False,"zIndex":-1,"specialColor":"#000000"}
    tick+=1
    add.append('{"type":"STRING","ticket":%d,"id":"%s"}||%s|'%(tick,newid(),json.dumps(body,separators=(",",":"),ensure_ascii=False)))
    print("silk",c["des"],pos)
out=[]
for r,l in zip(recs,lines):
    if r is None: out.append(""); continue
    out.append(json.dumps(r[0],separators=(",",":"),ensure_ascii=False)+"||"+json.dumps(r[1],separators=(",",":"),ensure_ascii=False)+"|")
out.extend(add)
open(P,"w",encoding="utf-8").write("\n".join(out)+"\n")
print("written",len(out))

