import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = Path(r"E:\比赛\挑战杯\08_七色合成数据\output_7ch\HSIL\14. Deep-layer_Dysplastic_Cells\001_2678_7585")


def rd(p):
    a = np.array(Image.open(p)).astype(np.float32)
    return a / 65535.0 if a.max() > 255 else a / 255.0


def lap_var(x):
    k = np.zeros_like(x)
    k[1:-1, 1:-1] = (x[:-2, 1:-1] + x[2:, 1:-1] + x[1:-1, :-2] + x[1:-1, 2:] - 4 * x[1:-1, 1:-1])
    return float(k.var() * 1e4)


chs = [rd(D / f"CH{i}.png") for i in range(1, 8)]
print(f"shape={chs[0].shape}")
for i, c in enumerate(chs, 1):
    print(f"CH{i}: mean={c.mean():.4f} p99={np.percentile(c,99):.3f} lap_var={lap_var(c):7.3f}")

# 通道间差异
for i in range(7):
    row = " ".join(f"{(np.abs(chs[i]-chs[j]).mean()*1000):5.1f}" for j in range(7))
    print(f"|CH{i+1}-CHj| x1000: {row}")

edof = rd(D / "aux" / "edof.png")
print(f"EDOF lap_var={lap_var(edof):.3f}")

# 找出细胞区域（用 EDOF 暗区质心）并做 2x 放大对比
import math
h, w = edof.shape
thr = np.percentile(edof, 12)
ys, xs = np.where(edof < thr)
cy, cx = int(ys.mean()), int(xs.mean())
print(f"cell centroid=({cy},{cx})")
half = 110
y0, y1 = max(0, cy - half), min(h, cy + half)
x0, x1 = max(0, cx - half), min(w, cx + half)

tiles = []
for i in (0, 3, 6):
    crop = chs[i][y0:y1, x0:x1]
    crop = (crop - crop.min()) / max(1e-6, crop.max() - crop.min())
    big = np.array(Image.fromarray((crop * 255).astype(np.uint8)).resize(
        ((x1 - x0) * 2, (y1 - y0) * 2), Image.LANCZOS))
    tiles.append(big)

sep = np.full((tiles[0].shape[0], 6), 255, np.uint8)
row = np.concatenate([tiles[0], sep, tiles[1], sep, tiles[2]], axis=1)
Image.fromarray(row).save(Path(r"E:\比赛\挑战杯\08_七色合成数据\tmp_ch_zoom.jpg"), quality=94)
print("saved tmp_ch_zoom.jpg")
