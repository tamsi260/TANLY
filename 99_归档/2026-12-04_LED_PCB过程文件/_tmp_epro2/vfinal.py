import json,sys,zipfile
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile(r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04_已修改.epro2")
raw=z.read("LED驱动板.epru").decode("utf-8-sig").split("\n")
n=0;types={}
for l in raw:
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h); json.loads(b.rstrip("|\r\n ") or "{}")
    types[hd.get("type")]=types.get(hd.get("type"),0)+1; n+=1
print("records",n)
print({k:types[k] for k in ("LINE","VIA","STRING","COMPONENT","PAD_NET","POUR")})
# spot check
for l in raw:
    if "f929abf42eb6e024" in l or "3e4868b1bb7be566" in l: print(l[l.find("||")+2:])
for l in raw:
    if '"centerX":2346' in l and '"centerY":1898' in l: print("via ok")
