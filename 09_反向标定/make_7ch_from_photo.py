# -*- coding: utf-8 -*-
"""把一张真实显微照片拆成 7 张分波长图（可直接拖进七色重建程序测试）。

物理模型与 07 目录的 V3 仿真一致：
  每个波长 λ_i 对应一个固定焦面 z_i；物面高度 h(x,y) 相对焦面的离焦量
  决定模糊量 σ = hypot(σ_衍射, 0.32·NA·|h - z_i|)（单位：像素），再做高斯模糊。

用法:
  python make_7ch_from_photo.py --img 原图/chip_50x_microscope.jpg --out 7ch_芯片显微
  python make_7ch_from_photo.py --img 原图/wafer_dic_nomarski.jpg --out 7ch_晶圆DIC --h-range 8
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

BASE = Path(__file__).resolve().parent

# 与 07_七色超景深重建程序/reconstruct_7ch_v2.py 的设计通道表一致
LAMBDAS = [459, 478, 500, 524, 551, 584, 626]
Z_CENTERS = [-114.5, -87.4, -57.5, -29.0, -1.0, 28.2, 57.0]
NA = 0.44
SIGMA0_UM = 0.231          # 衍射极限 σ ≈ 0.21·λ/NA，取中值波长
SIGMA_CAP_PX = 24.0


def load_gray(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    return np.asarray(im).astype(np.float32).mean(2) / 255.0


def resample_to(g: np.ndarray, src_um: float, dst_um: float, size: int) -> np.ndarray:
    """按物理尺度重采样到 dst_um/px，再中心裁 size×size。"""
    scale = src_um / dst_um
    im = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8))
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    if a.shape[0] < size or a.shape[1] < size:
        pad = [(0, max(0, size - a.shape[0])), (0, max(0, size - a.shape[1]))]
        a = np.pad(a, pad, mode="reflect")
    y0 = (a.shape[0] - size) // 2
    x0 = (a.shape[1] - size) // 2
    return a[y0:y0 + size, x0:x0 + size]


def height_from_gray(g: np.ndarray, h_rms: float, h_max: float) -> np.ndarray:
    """把明暗结构转成高度起伏（亮=高），带轻度平滑，避免像素级噪声变成假台阶。"""
    s = gaussian_filter(g, 1.2)
    s = (s - s.mean()) / max(s.std(), 1e-6)
    h = s * h_rms
    return np.clip(h, -h_max, h_max)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--img", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--px-um", type=float, default=0.148, help="输出像元尺寸 µm/px")
    ap.add_argument("--src-um", type=float, default=0.069, help="原图像元尺寸 µm/px")
    ap.add_argument("--size", type=int, default=960)
    ap.add_argument("--h-rms", type=float, default=4.0, help="形貌起伏 RMS（µm）")
    ap.add_argument("--h-max", type=float, default=12.0, help="形貌限幅（µm）")
    ap.add_argument("--noise", type=float, default=0.008)
    ap.add_argument("--z-span", type=float, default=0.0,
                    help=">0 时改用等间距虚拟焦面表（跨 ±z-span/2 µm），并输出配套 CSV")
    args = ap.parse_args()

    out = Path(args.out)
    if not out.is_absolute():
        out = BASE / out
    out.mkdir(parents=True, exist_ok=True)

    g = load_gray(BASE / args.img if not Path(args.img).is_absolute() else Path(args.img))
    tex = resample_to(g, args.src_um, args.px_um, args.size)
    h = height_from_gray(tex, args.h_rms, args.h_max)

    zs = Z_CENTERS
    if args.z_span > 0:
        zs = list(np.linspace(-args.z_span / 2, args.z_span / 2, len(LAMBDAS)))
        (out / "zemax_axial_curve_测试.csv").write_text(
            "wavelength_um,z_focus_um\n" + "".join(
                f"{l / 1000.0:.3f},{z:.3f}\n" for l, z in zip(LAMBDAS, zs)), encoding="utf-8")

    rng = np.random.default_rng(7)
    frames = []
    info = []
    for i, (lam, zc) in enumerate(zip(LAMBDAS, zs)):
        dz = h - zc                      # 相对焦面的离焦量（µm）
        sig_um = np.hypot(SIGMA0_UM * lam / 551.0, 0.32 * NA * np.abs(dz))
        sig_px = np.minimum(sig_um / args.px_um, SIGMA_CAP_PX)
        # 不同波长的响应差异：短波散射强、对比度略低
        resp = 1.0 + 0.04 * (lam - 551.0) / 100.0
        img = np.empty_like(tex)
        # 按离焦量分档模糊（同一档共用一次卷积）
        levels = np.round(sig_px).astype(np.int32)
        for lv in np.unique(levels):
            m = levels == lv
            img[m] = gaussian_filter(tex, float(lv))[m] if lv > 0 else tex[m]
        img = np.clip(img * resp, 0, 1)
        img = img + rng.normal(0, args.noise, img.shape)
        img = np.clip(img, 0, 1)
        frames.append(img)

        u16 = (img * 65535.0).astype(np.uint16)
        Image.fromarray(u16).save(out / f"CH{i + 1}.png")
        info.append({
            "channel": f"CH{i + 1}",
            "wavelength_nm": lam,
            "focus_um": zc,
            "mean": round(float(img.mean()), 4),
            "defocus_range_um": [round(float(dz.min()), 2), round(float(dz.max()), 2)],
        })

    # 深度真值：16 bit，编码 v/256 - 114.5 = µm（与重建程序 --gt-encoding 一致）
    gt = np.clip((h + 114.5) * 256.0, 0, 65535).astype(np.uint16)
    Image.fromarray(gt).save(out / "depth_gt.png")

    # 中文说明
    msg = (
        "来源：%s\n"
        "像元：%.3f µm/px，视场：%.1f × %.1f µm\n"
        "通道：%s\n"
        "形貌：RMS %.1f µm，限幅 ±%.1f µm（真值见 depth_gt.png，编码 v/256-114.5）\n"
        "焦面表：%s\n"
        "7 张图可直接拖进「七色超景深3D重建.exe」，或用:\n"
        "  python reconstruct_7ch_v2.py --input-dir 本目录 --output-dir 输出 "
        "--curve-csv 本目录\\zemax_axial_curve_测试.csv\n"
        % (args.img, args.px_um, args.size * args.px_um, args.size * args.px_um,
           " / ".join("%d nm" % l for l in LAMBDAS), args.h_rms, args.h_max,
           " / ".join("%d nm@%+.1f µm" % (l, z) for l, z in zip(LAMBDAS, zs)))
    )
    (out / "说明.txt").write_text(msg, encoding="utf-8")
    (out / "meta.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(msg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
