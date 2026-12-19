import zipfile,os,sys,json
sys.stdout.reconfigure(encoding="utf-8")
src=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出\ProPrj_LED驱动板-3__2026-12-16.epro2"
out=r"E:\比赛\挑战杯\_tmp_chk2"
os.makedirs(out,exist_ok=True)
z=zipfile.ZipFile(src)
for n in z.namelist():
    print(n, z.getinfo(n).file_size)
    z.extract(n,out)
