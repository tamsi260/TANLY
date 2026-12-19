import sys, zipfile, os
sys.stdout.reconfigure(encoding="utf-8")
from xml.etree import ElementTree as ET
W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def docx_paras(p):
    z=zipfile.ZipFile(p); xm=ET.fromstring(z.read("word/document.xml"))
    out=[]
    for para in xm.iter(W+"p"):
        ts=[t.text or "" for t in para.iter(W+"t")]
        s="".join(ts).strip()
        if s: out.append(s)
    return out
p=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图\7色LED控制板硬件设计与BOM清单.docx"
ps=docx_paras(p)
print("N=",len(ps))
for i,s in enumerate(ps): print(f"[{i}] {s[:220]}")
