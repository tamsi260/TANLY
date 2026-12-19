import zipfile,sys,json,os
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\99_归档\2026-12-04_LED_PCB过程文件\ProPrj_LED驱动板_2026-12-04.epro2"
z=zipfile.ZipFile(p)
for n in z.namelist():
    print(n,z.getinfo(n).file_size)
    if n.endswith(".epru"): open(r"E:\比赛\挑战杯\_tmp_chk\orig_2026-12-04.epru","wb").write(z.read(n))
