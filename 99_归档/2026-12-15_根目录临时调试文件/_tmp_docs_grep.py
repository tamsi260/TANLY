import sys,os,glob,re
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
for p in glob.glob(r"03_硬件资料\**\*.docx",recursive=True)+glob.glob(r"01_技术方案_V3\*.docx")+glob.glob(r"08_实验日志\*.md"):
    try:
        if p.endswith(".docx"):
            d=Document(p); txt="\n".join(x.text for x in d.paragraphs)
            for t in d.tables:
                for r in t.rows: txt+="\n"+" | ".join(c.text for c in r.cells)
        else: txt=open(p,encoding="utf-8").read()
    except Exception as e: print("ERR",p,e); continue
    for k in ["端帽","抱箍","垫高","垫圈","7.85","29.8","14.5","6.0×48.5","48.5","微网格石英片","Φ8.0"]:
        if k in txt:
            i=txt.find(k); print(f"[{os.path.basename(p)}] {k}: ...{txt[max(0,i-80):i+120].replace(chr(10),' ')}...")
