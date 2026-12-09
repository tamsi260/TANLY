import json,sys
sys.stdout.reconfigure(encoding="utf-8")
THIN={"0c8fa5768a442109","1837c3a5c7a55d00","1a4903ca4281e6f4","6afb330821e49300",
      "70b1e11e708af043","a8f152e35a294084","b43e6f75f22c96e2","3e4868b1bb7be566"}
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
for l in D["lines"]:
    if l["id"] in THIN: l["w"]=7.2
json.dump(D,open("full_dump_fixed.json","w",encoding="utf-8"),ensure_ascii=False)
# epru
P="LED驱动板_fixed.epru"
lines=open(P,encoding="utf-8-sig").read().split("\n")
out=[];n=0
for l in lines:
    if not l.strip(): out.append(l); continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
    hd=json.loads(h)
    if hd.get("type")=="LINE" and hd.get("id") in THIN:
        bd=json.loads(bt); bd["width"]=7.2; n+=1
        out.append(h+"||"+json.dumps(bd,separators=(",",":"),ensure_ascii=False)+"|")
    else: out.append(l)
open(P,"w",encoding="utf-8").write("\n".join(out))
print("epru thinned",n)
