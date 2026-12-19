import sys, zipfile, re
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
p=r"01_技术方案_V3\技术方案_V3.1_共轭微网格主被动混合色差超景深三维显微说明.docx"
d=Document(p)
txt="\n".join(pr.text for pr in d.paragraphs)
for t in d.tables:
    for r in t.rows:
        txt+="\n"+" | ".join(c.text for c in r.cells)
print("len",len(txt))
keys=["端帽","微网格","垫圈","抱箍","7.85","29.8","14.5","弹性","六角","锥形","PTFE","壁厚","LED 碰撞","贴平"]
for k in keys:
    for m in re.finditer(re.escape(k),txt):
        s=max(0,m.start()-120); e=min(len(txt),m.end()+160)
        print("["+k+"]",txt[s:e].replace("\n"," "))
        break
