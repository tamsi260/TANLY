import sys
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
p=r"01_技术方案_V3\可行性评估与实施方案_V3.1_共轭微网格主被动混合色差超景深三维显微镜.docx"
d=Document(p)
txt="\n".join(x.text for x in d.paragraphs)
i=txt.find("端帽")
print(txt[max(0,i-2500):i+4500])
