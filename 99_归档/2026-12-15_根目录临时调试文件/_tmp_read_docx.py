import docx, sys
sys.stdout.reconfigure(encoding="utf-8")
for fn in [r"03_硬件资料\03_光源与PCB设计\01_设计方案与配图\7色LED控制板硬件设计与BOM清单.docx",
           r"03_硬件资料\03_光源与PCB设计\01_设计方案与配图\LED驱动与光源板BOM清单.docx"]:
    print("="*30, fn)
    d = docx.Document(fn)
    for p in d.paragraphs:
        t = p.text.strip()
        if t: print(t)
    for ti, tb in enumerate(d.tables):
        print(f"--- TABLE {ti} ---")
        for row in tb.rows:
            print(" | ".join(c.text.strip().replace("\n"," ") for c in row.cells))
