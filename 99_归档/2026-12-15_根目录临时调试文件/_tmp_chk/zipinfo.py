import zipfile,sys,os,json
sys.stdout.reconfigure(encoding="utf-8")
base=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出"
for f in ["LED驱动板.epro2","ProPrj_LED驱动板-3_2026-12-05.epro2","PCB1.epro2"]:
    p=os.path.join(base,f)
    print("="*20,f,os.path.getsize(p))
    z=zipfile.ZipFile(p)
    for n in z.namelist(): print("  ",n,z.getinfo(n).file_size)
    if f=="LED驱动板.epro2":
        for n in z.namelist():
            if n.endswith(".epru"):
                open(r"E:\比赛\挑战杯\_tmp_chk\LED驱动板.epru","wb").write(z.read(n))
                print("  extracted",n)
