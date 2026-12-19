import sys
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
p=r"01_技术方案_V3\可行性评估与实施方案_V3.1_共轭微网格主被动混合色差超景深三维显微镜.docx"
d=Document(p)
print("tables:",len(d.tables))
for ti,t in enumerate(d.tables):
    print(f"=== table {ti} ({len(t.rows)}x{len(t.columns)}) ===")
    for r in t.rows:
        cells=[c.text.replace("\n"," ") for c in r.cells]
        print(" | ".join(cells)[:400])
