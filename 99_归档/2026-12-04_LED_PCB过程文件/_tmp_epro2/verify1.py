import json,sys,zipfile
sys.stdout.reconfigure(encoding="utf-8")
raw=open("LED驱动板_fixed.epru",encoding="utf-8-sig").read().split("\n")
recs=[]
for l in raw:
    if not l.strip(): continue
    h,b=l.split("||",1); bt=b.rstrip("|\r\n ")
    recs.append((json.loads(h),json.loads(bt) if bt not in ("","|") else {}))
print("records",len(recs))
for h,b in recs:
    if h.get("type")=="COMPONENT" and h["id"]=="fd49f6a475a5832e":
        print("D1 angle",b["angle"])
    if h.get("type")=="PAD_NET" and h["id"].startswith('["PAD_NET","fd49f6a475a5832e"'):
        print(h["id"],b["padNet"])
    if h.get("type")=="LINE" and b.get("netName")=="V_COM" and b.get("layerId")==2 and abs(b.get("startX",0)-2330)<0.5:
        print("newvcom",b)
print("--- zip")
z=zipfile.ZipFile(r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04.epro2")
for n in z.namelist(): print(repr(n),z.getinfo(n).file_size)
