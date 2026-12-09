# -*- coding: utf-8 -*-
"""临时：把某个 CCCID 视场的 11 层焦面拼成一张条带图，检查焦栈的离焦变化。"""
import io, re, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import gen_7ch_from_cccid as G

zp = G.DATASET_DIR / "CCCID_V2_HSIL.zip"
fields = G.collect_fields(zp)
key, names = fields[0]
print(key, len(names))
zf = zipfile.ZipFile(zp)
planes = G.read_stack(zf, names)          # (11,384,384,3)
print(planes.shape, planes.min(), planes.max())

n = planes.shape[0]
t = 320
sheet = Image.new("RGB", (n * t, t + 14), (250, 250, 250))
from PIL import ImageDraw
d = ImageDraw.Draw(sheet)
for i in range(n):
    a = (np.clip(planes[i], 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(a).resize((t, t), Image.LANCZOS)
    sheet.paste(im, (i * t, 0))
    d.text((i * t + 4, t + 2), f"plane {i}", fill=(0, 0, 0))
sheet.save(Path(__file__).parent / "tmp_stack_strip.jpg", quality=90)

# 每层与原图均值差异，看焦面变化是否明显
lum = planes.mean(axis=3)
for i in range(n):
    fm = G.focus_map(lum[i])
    print(f"plane {i}: mean={lum[i].mean():.4f} focus_mean={fm.mean():.6f} focus_p99={np.percentile(fm,99):.6f}")
