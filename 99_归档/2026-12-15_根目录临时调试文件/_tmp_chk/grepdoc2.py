import zipfile,re,sys,glob,os
sys.stdout.reconfigure(encoding="utf-8")
for p in glob.glob(r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\*.docx"):
    z=zipfile.ZipFile(p); xml=z.read("word/document.xml").decode("utf-8")
    txt=re.sub(r"<[^>]+>","",xml)
    print("=====",os.path.basename(p),len(txt))
    for kw in ["RPD","NTC","热敏","下拉","TPM2","10K-B3950","VREF"]:
        c=txt.count(kw)
        if c: print("  ",kw,c)
