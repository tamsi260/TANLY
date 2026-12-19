import zipfile,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\7色LED控制板硬件设计与BOM清单.docx"
xml=zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
txt=re.sub(r"<[^>]+>","",xml)
for m in re.finditer("RPD",txt):
    s=max(0,m.start()-100); print("...",txt[s:m.start()+160],"...")
print("=== BOM doc RPD")
p2=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\LED驱动与光源板BOM清单.docx"
xml=zipfile.ZipFile(p2).read("word/document.xml").decode("utf-8")
txt=re.sub(r"<[^>]+>","",xml)
for m in re.finditer("RPD",txt):
    s=max(0,m.start()-100); print("...",txt[s:m.start()+160],"...")
