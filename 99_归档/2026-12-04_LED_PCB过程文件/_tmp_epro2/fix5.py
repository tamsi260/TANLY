import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n")
out=[];nv=0;nl=0
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n "); hd=json.loads(h); bd=json.loads(bt)
    ch=False
    if hd.get("type")=="VIA" and bd.get("holeDiameter")==10 and bd.get("viaDiameter")==18:
        bd["holeDiameter"]=12; bd["viaDiameter"]=24; ch=True; nv+=1
    elif hd.get("type")=="VIA" and abs(bd.get("centerX",0)-2359.32)<0.5 and abs(bd.get("centerY",0)-1903.72)<0.5:
        bd["centerX"]=2346; bd["centerY"]=1898; ch=True; nl+=1
    elif hd.get("type")=="LINE" and "startY" in bd:
        if hd["id"] in ("f929abf42eb6e024","e9770cad10f3bc52"):
            bd["endY"]=2020.0; ch=True; nl+=1
        elif hd["id"] in ("3e4868b1bb7be566","4cf69bf1a483d266"):
            bd["endX"]=2346.0; bd["endY"]=1898.0; ch=True; nl+=1
    out.append(h+"||"+json.dumps(bd,separators=(",",":"),ensure_ascii=False)+"|" if ch else l)
open(P,"w",encoding="utf-8").write("\n".join(out))
print("vias",nv,"lines",nl)
