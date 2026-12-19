import zipfile,re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\LED驱动与光源板BOM清单.docx"
z=zipfile.ZipFile(p)
xml=z.read("word/document.xml").decode("utf-8")
# split into tables
tables=re.findall(r"<w:tbl>.*?</w:tbl>",xml,re.S)
print("tables:",len(tables))
for ti,tb in enumerate(tables):
    rows=re.findall(r"<w:tr[ >].*?</w:tr>",tb,re.S)
    print("=== table",ti,"rows",len(rows))
    for r in rows:
        cells=re.findall(r"<w:tc>.*?</w:tc>",r,re.S)
        out=[]
        for c in cells:
            txt="".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>",c))
            out.append(txt.strip())
        print(" | ".join(out))
