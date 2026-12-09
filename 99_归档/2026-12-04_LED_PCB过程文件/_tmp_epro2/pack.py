import zipfile,shutil,os,sys
sys.stdout.reconfigure(encoding="utf-8")
SRC=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04.epro2"
DST=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04_已修改.epro2"
NEW=r"LED驱动板_fixed.epru"
zin=zipfile.ZipFile(SRC)
zout=zipfile.ZipFile(DST,"w",zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    if it.filename.endswith(".epru"):
        zout.writestr(it,open(NEW,"rb").read())
    elif it.is_dir():
        zout.writestr(it,"")
    else:
        zout.writestr(it,zin.read(it.filename))
zout.close()
print("written",DST,os.path.getsize(DST))
z=zipfile.ZipFile(DST); print(z.namelist(), [z.getinfo(n).file_size for n in z.namelist()])
print(z.read("LED驱动板.epru")[:120])
