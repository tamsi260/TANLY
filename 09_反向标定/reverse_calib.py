# -*- coding: utf-8 -*-
"""反向标定：从真实显微图里量出像素尺度、特征周期、边缘模糊长度。

用法:
  python reverse_calib.py --img 原图/photoresist_sem.jpg --bar-px 0 --bar-um 1.0
  python reverse_calib.py --img 原图/chip_50x_microscope.jpg --px-um 0.02

不带 --px-um 时只输出像素单位的结果。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def load_gray(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    return a.mean(axis=2)


def find_scale_bar_px(g: np.ndarray, rows: int = 40, thr: float = 0.75) -> tuple[int, int]:
    """在图片最底部若干行里找最长的亮水平条，返回 (像素长度, 所在行)。"""
    h, w = g.shape
    best = (0, -1)
    for y in range(max(0, h - rows), h):
        row = g[y] > thr
        # 最长连续 True
        idx = np.flatnonzero(np.diff(np.r_[0, row.view(np.int8), 0]))
        starts, ends = idx[::2], idx[1::2]
        if len(starts):
            k = int(np.argmax(ends - starts))
            ln = int(ends[k] - starts[k])
            if ln > best[0]:
                best = (ln, y)
    return best


def dominant_period(g: np.ndarray, axis: int, lo: float = 4.0, hi: float = 200.0) -> float:
    """沿某一轴做一维功率谱平均，返回主峰对应的周期（像素）。"""
    x = g - g.mean()
    prof = x.mean(axis=1 - axis) if axis in (0, 1) else x.mean(axis=1)
    prof = prof - gaussian_filter(prof, 8.0)
    n = len(prof)
    spec = np.abs(np.fft.rfft(prof * np.hanning(n))) ** 2
    freqs = np.fft.rfftfreq(n)
    sel = (freqs > 1.0 / hi) & (freqs < 1.0 / lo)
    if not sel.any():
        return float("nan")
    k = np.argmax(spec[sel])
    return float(1.0 / freqs[sel][k])


def edge_sigma(g: np.ndarray, axis: int = 1, n_edge: int = 40) -> float:
    """用最强梯度剖面的 10–90% 上升宽度估计高斯模糊 sigma（像素）。"""
    grad = np.abs(np.diff(g, axis=axis))
    prof = grad.mean(axis=1 - axis)
    order = np.argsort(prof)[::-1][:n_edge]
    widths = []
    for k in order:
        line = g[k] if axis == 1 else g[:, k]
        d = np.abs(np.diff(line))
        j = int(np.argmax(d))
        lo_i, hi_i = max(0, j - 25), min(len(line), j + 26)
        seg = line[lo_i:hi_i]
        if len(seg) < 10:
            continue
        p5, p95 = np.percentile(seg, 5), np.percentile(seg, 95)
        if p95 - p5 < 0.05:
            continue
        rising = np.flatnonzero(seg > p5 + 0.1 * (p95 - p5))[0]
        falling = np.flatnonzero(seg > p5 + 0.9 * (p95 - p5))[0]
        widths.append(max(1.0, float(falling - rising)))
    if not widths:
        return float("nan")
    w = float(np.median(widths))
    return w / 2.563  # 10-90% 宽度 ≈ 2.563 σ（高斯阶跃响应）


def measure(path: Path, bar_px: int, bar_um: float, px_um: float) -> dict:
    g = load_gray(path)
    h, w = g.shape
    out = {"file": path.name, "size": [w, h], "mean": round(float(g.mean()), 4),
           "std": round(float(g.std()), 4)}

    # 1) 比例尺
    if bar_px <= 0:
        bar_px, bar_y = find_scale_bar_px(g)
    else:
        bar_y = -1
    out["scale_bar_px"] = int(bar_px)
    out["scale_bar_row"] = int(bar_y)
    if bar_px > 0 and bar_um > 0:
        px_um = bar_um / bar_px
    out["px_um"] = round(float(px_um), 6) if px_um > 0 else None

    # 2) 周期结构（两个方向）
    out["period_px_x"] = round(dominant_period(g, axis=1), 2)
    out["period_px_y"] = round(dominant_period(g, axis=0), 2)

    # 3) 边缘模糊
    out["edge_sigma_px"] = round(edge_sigma(g, axis=1), 3)
    out["edge_sigma_px_v"] = round(edge_sigma(g, axis=0), 3)

    if out["px_um"]:
        s = out["edge_sigma_px"] * out["px_um"]
        out["edge_sigma_um"] = round(s, 3)
        out["equivalent_res_um"] = round(2.355 * s, 3)
        for k in ("period_px_x", "period_px_y"):
            if np.isfinite(out[k]):
                out[k.replace("_px_", "_um_")] = round(out[k] * out["px_um"], 2)
        out["fov_um"] = [round(w * out["px_um"], 1), round(h * out["px_um"], 1)]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--img", required=True)
    ap.add_argument("--bar-px", type=int, default=0, help="比例尺像素长度，0=自动检测")
    ap.add_argument("--bar-um", type=float, default=0.0, help="比例尺物理长度（µm）")
    ap.add_argument("--px-um", type=float, default=0.0, help="直接给定像素尺寸（µm/px）")
    ap.add_argument("--json", default="", help="把结果追加写入该 json 文件")
    args = ap.parse_args()

    res = measure(Path(args.img), args.bar_px, args.bar_um, args.px_um)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if args.json:
        p = Path(args.json)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        data.append(res)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
