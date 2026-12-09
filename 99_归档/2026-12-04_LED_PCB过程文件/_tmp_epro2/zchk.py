import zipfile,json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
Z=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04_已修改.epro2"
z=zipfile.ZipFile(Z); data=z.read("LED驱动板.epru").decode("utf-8-sig")
vs=collections.Counter(); ws=collections.Counter(); bad=0; n=0; types=collections.Counter()
for l in data.split("\n"):
    if not l.strip(): continue
    try:
        h,b=l.split("||",1); hd=json.loads(h); bd=json.loads(b.rstrip("|\r\n ")); n+=1
    except Exception: bad+=1; continue
    types[hd.get("type")]+=1
    if hd.get("type")=="VIA": vs[(bd["holeDiameter"],bd["viaDiameter"])]+=1
    if hd.get("type")=="LINE" and "netName" in bd: ws[bd.get("width")]+=1
print("records",n,"bad",bad)
print("vias",dict(vs)); print("widths",dict(ws))
print("types",{k:types[k] for k in ["LINE","VIA","STRING","COMPONENT","PAD_NET","POUR","POLY","RULE"]})
print("has e21da1:","e21da1fc84deb409" in data)
