import sys,zipfile,re
sys.stdout.reconfigure(encoding="utf-8")
from xml.etree import ElementTree as ET
W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def paras(p):
    z=zipfile.ZipFile(p); xm=ET.fromstring(z.read("word/document.xml"))
    return ["".join(t.text or "" for t in para.iter(W+"t")).strip() for para in xm.iter(W+"p")]
import glob
for p in glob.glob(r"E:\比赛\挑战杯\01_技术方案_V3\*.docx"):
    ps=paras(p)
    hs=[s for s in ps if re.search(r"12 ?V|10\.0 ?V|V_COM|XL4015|预降压",s)]
    print("===",p.split("\\")[-1],len(hs))
    for s in hs[:12]: print("  ",s[:150])
