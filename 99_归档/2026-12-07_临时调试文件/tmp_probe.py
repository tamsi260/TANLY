import zipfile, io
from PIL import Image
z = r"E:\比赛\挑战杯\05_数据集\CCCID_V2_20807462\CCCID_V2_HSIL.zip"
zf = zipfile.ZipFile(z)
names = [n for n in zf.namelist() if n.lower().endswith(".jpeg")]
print("n_jpeg", len(names))
for n in names[:3]:
    im = Image.open(io.BytesIO(zf.read(n)))
    print(n, im.size, im.mode, im.info.get("dpi"))
# group by field
import re, collections
g = collections.Counter()
for n in names:
    m = re.search(r"_\((\d+),(\d+),(\d+)\)", n)
    cls = n.split("/")[1]
    g[(cls, m.group(1), m.group(2))] += 1
print("fields", len(g), "planes-per-field", collections.Counter(g.values()))
print("classes", collections.Counter(k[0] for k in g))
