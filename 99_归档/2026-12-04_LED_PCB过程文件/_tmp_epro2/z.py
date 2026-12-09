import json,sys,zipfile
sys.stdout.reconfigure(encoding="utf-8")
z=zipfile.ZipFile(r"..\03_硬件资料\03_光源与PCB设计\ProPrj_LED驱动板_2026-12-04.epro2")
print("ZIP:", [(i.filename,i.file_size) for i in z.infolist()])
