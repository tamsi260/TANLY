import sys
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
p=r"01_技术方案_V3\技术方案_V3.1_共轭微网格主被动混合色差超景深三维显微说明.docx"
d=Document(p)
txt="\n".join(pr.text for pr in d.paragraphs)
i=txt.find("3.3　与现有")
if i<0: i=txt.find("3.3")
print(txt[i:i+3500])
print("=== TABLES ===")
for ti,t in enumerate(d.tables):
    print(f"--- table {ti} ---")
    for r in t.rows:
        print(" | ".join(c.text for c in r.cells))
