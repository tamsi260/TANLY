import zipfile, sys
sys.stdout.reconfigure(encoding="utf-8")
for fn in [r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出\ProPrj_LED驱动板-3_2026-12-05.epro2",
           r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出\LED驱动板.epro2"]:
    z = zipfile.ZipFile(fn)
    print(fn)
    for i in z.infolist(): print("  ", i.filename, i.file_size)
