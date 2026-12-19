import sys,os
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
p=r"03_硬件资料\03_光源与PCB设计\01_设计方案与配图\7色LED光源PCB优化设计方案_16颗双环对称共阳极8脚版.docx"
d=Document(p)
txt="\n".join(x.text for x in d.paragraphs)
for t in d.tables:
    for r in t.rows: txt+="\n"+" | ".join(c.text for c in r.cells)
import re
for k in ["PTFE","Φ13.6","13.6","锥","入射","贴平","悬空","LED","15.0","散射","入口"]:
    for m in re.finditer(re.escape(k),txt):
        s=max(0,m.start()-100); e=min(len(txt),m.end()+150)
        print(f"[{k}]",txt[s:e].replace("\n"," ")); break
