# -*- coding: utf-8 -*-
"""反标定标注图：SEM 比例尺 + 芯片显微图的周期结构（FFT 峰值）。"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

BASE = Path(__file__).resolve().parent
FONT = None
for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"):
    try:
        FONT = ImageFont.truetype(p, 26)
        break
    except Exception:
        continue


def main() -> int:
    canvas = Image.new("RGB", (1560, 1000), (255, 255, 255))
    dr = ImageDraw.Draw(canvas)

    # 左：SEM，标出 1 µm 标尺
    sem = Image.open(BASE / "原图/photoresist_sem.jpg").convert("RGB")
    ImageDraw.Draw(sem).line([(186, 490), (331, 490)], fill=(255, 30, 30), width=3)
    ImageDraw.Draw(sem).line([(186, 482), (186, 498)], fill=(255, 30, 30), width=3)
    ImageDraw.Draw(sem).line([(331, 482), (331, 498)], fill=(255, 30, 30), width=3)
    sem2 = sem.resize((880, int(880 * sem.height / sem.width)), Image.LANCZOS)
    canvas.paste(sem2, (20, 40))
    dr.text((20, 6), "① 绝对标定锚：SEM 自带 1 µm 标尺（≈145 px）", fill=(0, 0, 0), font=FONT)
    dr.text((20, 60 + sem2.height), "→ 6.9 nm/px，视场 4.4 × 3.6 µm，与 25000× 标称自洽",
            fill=(0, 0, 0), font=FONT)

    # 右上：芯片显微图局部
    chip = Image.open(BASE / "原图/chip_50x_microscope.jpg").convert("RGB")
    w, h = chip.size
    crop = chip.crop((int(w * 0.32), int(h * 0.30), int(w * 0.32) + 1400, int(h * 0.30) + 900))
    crop.thumbnail((620, 400), Image.LANCZOS)
    canvas.paste(crop, (930, 40))
    dr.text((930, 6), "② 芯片光学显微图（50×）：周期性金属层", fill=(0, 0, 0), font=FONT)

    # 右下：FFT 幅度谱
    g = np.asarray(chip.convert("L")).astype(np.float32) / 255.0
    g = g - g.mean()
    win = np.outer(np.hanning(g.shape[0]), np.hanning(g.shape[1]))
    sp = np.log1p(20 * np.abs(np.fft.fftshift(np.fft.fft2(g * win))))
    fig, ax = plt.subplots(figsize=(5.6, 3.9), dpi=130)
    ax.imshow(sp, cmap="magma")
    ax.set_xlim(sp.shape[1] // 2 - 90, sp.shape[1] // 2 + 90)
    ax.set_ylim(sp.shape[0] // 2 - 90, sp.shape[0] // 2 + 90)
    ax.axhline(sp.shape[0] // 2, color="w", ls=":", lw=0.8)
    ax.axvline(sp.shape[1] // 2, color="w", ls=":", lw=0.8)
    ax.set_title("③ 二维频谱：竖直方向的峰值 → 周期 34 px", fontsize=10)
    ax.set_xticks([])
    ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(BASE / "tmp_fft.png")
    plt.close(fig)
    f = Image.open(BASE / "tmp_fft.png").convert("RGB")
    f.thumbnail((620, 430), Image.LANCZOS)
    canvas.paste(f, (930, 470))

    out = BASE / "反标定标注图.png"
    canvas.save(out)
    print("saved", out, canvas.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
