import json,sys
sys.stdout.reconfigure(encoding="utf-8")
raw=open(r"x\LED驱动板.epru",encoding="utf-8-sig").read().split("\n")
ok=0;bad=[]
for i,l in enumerate(raw):
    if not l.strip(): continue
    if "||" not in l: bad.append((i,"nobar",l[:80])); continue
    h,b=l.split("||",1)
    try: json.loads(h); 
    except Exception as e: bad.append((i,"hdr",str(e)[:40],l[:60])); continue
    try: json.loads(b.rstrip("|").rstrip("|\r\n "))
    except Exception as e: bad.append((i,"body",str(e)[:60],b[:120]))
    else: ok+=1
print("ok",ok,"bad",len(bad))
for x in bad[:6]: print(x)
