import sys, zipfile, re, os
sys.stdout.reconfigure(encoding="utf-8")
from xml.etree import ElementTree as ET
def docx_text(p):
    z=zipfile.ZipFile(p)
    x=z.read("word/document.xml")
    xm=ET.fromstring(x)
    ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    out=[]
    for para in xm.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        ts=[t.text or "" for t in para.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")]
        s="".join(ts).strip()
        if s: out.append(s)
    return out
base=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\01_设计方案与配图"
for fn in os.listdir(base):
    if fn.endswith(".docx"):
        ps=docx_text(os.path.join(base,fn))
        hits=[s for s in ps if re.search(r"XL4015|10\.0 ?V|10 ?V|降压|预降压|12V|V_COM|预稳压|DCDC|DC-DC|Buck|buck",s)]
        print("=== ",fn," hits:",len(hits))
        for s in hits[:40]: print("   ",s[:160])
