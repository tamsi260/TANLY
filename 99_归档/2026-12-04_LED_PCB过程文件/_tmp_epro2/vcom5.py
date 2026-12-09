import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n"); out=[]
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n ")); ch=False
    if hd.get("type")=="LINE":
        sx,sy,ex,ey=bd.get("startX"),bd.get("startY"),bd.get("endX"),bd.get("endY")
        if (sx,sy,ex,ey)==(2354.0,1763.8,2340.0,1763.8): bd["endX"]=2326.0; ch=True
        elif (sx,sy,ex,ey)==(2340.0,1763.8,2340.0,1882.9): bd["startX"]=2326.0; bd["endX"]=2326.0; ch=True
        elif (sx,sy,ex,ey)==(2340.0,1882.9,2282.71,1882.9): bd["startX"]=2326.0; ch=True
    out.append(h+"||"+json.dumps(bd,separators=(",",":"),ensure_ascii=False)+"|" if ch else l)
open(P,"w",encoding="utf-8").write("\n".join(out)); print("ok")
