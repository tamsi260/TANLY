import zipfile,sys
sys.stdout.reconfigure(encoding="utf-8")
for p in [r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04.epro2",
          r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04_已修改.epro2"]:
    z=zipfile.ZipFile(p); print(p.split("\\")[-1])
    for i in z.infolist(): print("  ",i.filename,i.file_size,i.date_time)
