import zipfile,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\7色LED控制板硬件设计与BOM清单.docx"
z=zipfile.ZipFile(p); xml=z.read("word/document.xml").decode("utf-8")
txt=re.sub(r"<w:p[ >].*?</w:p>", lambda m: "\n", xml)
txt=re.sub(r"<[^>]+>","",txt)
for kw in ["RPD","NTC","热敏","下拉","TPM2","10K-B3950"]:
    for m in re.finditer(kw,txt):
        s=max(0,m.start()-120); print(kw,": ...",txt[s:m.start()+160].replace("\n"," "),"...")
        break
print("---- full mentions of RPD:")
for m in re.finditer("RPD",txt):
    s=max(0,m.start()-80); print("  ...",txt[s:m.start()+120].replace("\n"," "))
