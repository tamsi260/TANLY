import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def rd(p):
    a = np.array(Image.open(p)).astype(np.float32)
    return a / 65535.0 if a.max() > 255 else a / 255.0


def norm(x):
    lo, hi = np.percentile(x, 0.5), np.percentile(x, 99.7)
    return np.clip((x - lo) / max(1e-6, hi - lo), 0, 1)


def zoom(x, f=2):
    return np.array(Image.fromarray((x * 255).astype(np.uint8)).resize(
        (x.shape[1] * f, x.shape[0] * f), Image.LANCZOS))


def strip(folder, tag):
    """一行：CH1 CH4 CH7 放大"""
    tiles = []
    edof = rd(folder / "aux" / "edof.png")
    thr = np.percentile(edof, 12)
    ys, xs = np.where(edof < thr)
    cy, cx = int(ys.mean()), int(xs.mean())
    half = 90
    y0, y1 = max(0, cy - half), min(edof.shape[0], cy + half)
    x0, x1 = max(0, cx - half), min(edof.shape[1], cx + half)
    for i in (1, 4, 7):
        c = rd(folder / f"CH{i}.png")[y0:y1, x0:x1]
        tiles.append(zoom(norm(c)))
    sep = np.full((tiles[0].shape[0], 8, 3), 255, np.uint8)
    row = np.concatenate([np.stack([t] * 3, -1) if t.ndim == 2 else t for t in tiles], axis=1) if False else None
    items = [np.stack([t, t, t], -1) for t in tiles]
    return np.concatenate([items[0], sep, items[1], sep, items[2]], axis=1)


base = Path(r"E:\比赛\挑战杯\08_七色合成数据")
pairs = [
    (base / r"output_7ch\HSIL\14. Deep-layer_Dysplastic_Cells\001_2678_7585", "k=17.2  z-span=171.5µm"),
    (base / r"output_preview30\HSIL\14. Deep-layer_Dysplastic_Cells\001_2678_7585", "k=3     z-span=30µm"),
]
rows = []
for d, tag in pairs:
    if not (d / "CH1.png").exists():
        print(f"[skip] {d}")
        continue
    rows.append(strip(d, tag))
    print(f"ok {tag}")

if rows:
    w = min(r.shape[1] for r in rows)
    rows = [r[:, :w] for r in rows]
    sepv = np.full((10, w, 3), 255, np.uint8)
    out = np.concatenate([rows[0], sepv, rows[1]], axis=0) if len(rows) > 1 else rows[0]
    Image.fromarray(out).save(base / "tmp_compare_k.jpg", quality=94)
    print("saved tmp_compare_k.jpg")
