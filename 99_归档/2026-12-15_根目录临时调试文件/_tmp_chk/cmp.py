import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
raw=open(p,encoding="utf-8",errors="ignore").read()
for pat in ("2857.2","2864.4","2865.6","2778.7","2872.8"):
    print("epru",pat,raw.count(pat))
p=r"E:\比赛\挑战杯\_tmp_chk\cb3_geom.json"
raw=open(p,encoding="utf-8",errors="ignore").read()
for pat in ("2857.2","2864.4","2865.6","2778.7"):
    print("geom",pat,raw.count(pat))
