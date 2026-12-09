# -*- coding: utf-8 -*-
"""
七色分时色差编码超景深显微镜（V3.0）—— 重建程序 v2（算法改进版）

相对原版 reconstruct_7ch.py 的改动（详见 算法评审与改进建议.md）：
  1. 通道模型改为「按设计波长取焦面」（原来把 z 区间等分 7 段再插值波长，通道焦面整体错位，
     最大偏差约 25 µm、轴向跨度少算 21 µm）—— 可用 --channel-mode bin 复现旧行为。
  2. 深度不再用「单通道 argmax + 三点抛物线」，改为 **PSF 响应对照表 + 7 维焦点向量匹配**
     （解析模板 R_i(z)=Σ_s 1/(σ_i(z)²+s²)，σ 来自衍射+几何离焦模型），
     匹配后在对数代价曲线上做局部抛物线做亚微米细化。
  3. 置信度由「峰值占比」改为 **模板匹配代价裕度**（次优谷 vs 最优谷）+ 纹理强度，
     并输出 confidence.png 与 valid_mask.png。
  4. 深度后处理改为「只在可信像素上做引导滤波（以 EDOF 为引导）+ 台阶禁跨」，
     不再用 σ=14 的归一化卷积把台阶抹圆。
  5. EDOF 融合权重逐通道按自身 p99 归一（避免暗通道被系统性压权），再经引导滤波细化。
  6. 新增多光谱真彩重建（7 个窄带响应 → CIE XYZ → sRGB）。
  7. 新增二进制 PLY、无 matplotlib 也能出汇总图（内置 turbo 色表 + 山体阴影 3D 预览）。
  8. 全程只依赖 numpy + Pillow（原版依赖 scipy/matplotlib）。

用法：
    python reconstruct_7ch_v2.py --input-dir "含 CH1..CH7 的文件夹" --output-dir out
    python reconstruct_7ch_v2.py --demo               # 内置仿真演示
    python reconstruct_7ch_v2.py --input-dir d --gt-depth aux/depth_um.png --gt-encoding 256:-114.5
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import struct
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# 0. 基础算子（全部 numpy 实现，不依赖 scipy）
# ---------------------------------------------------------------------------


def _fft_shape(n: int) -> int:
    return int(2 ** math.ceil(math.log2(max(n, 2))))


def gaussian_blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """频域高斯模糊（反射填充抑制环绕）。sigma<=0.05 时直接返回副本。"""
    img = np.asarray(img, dtype=np.float32)
    if sigma is None or sigma <= 0.05:
        return img.copy()
    h, w = img.shape
    pad = int(min(64, max(4, round(3.0 * sigma))))
    p = np.pad(img, pad, mode="reflect")
    ph, pw = p.shape
    fh, fw = max(ph, h + 8), max(pw, w + 8)
    fy = np.fft.fftfreq(fh)[:, None].astype(np.float32)
    fx = np.fft.fftfreq(fw)[None, :].astype(np.float32)
    H = np.exp(-2.0 * (np.pi ** 2) * (sigma ** 2) * (fx ** 2 + fy ** 2)).astype(np.float32)
    F = np.fft.rfft2(p, s=(fh, fw))
    out = np.fft.irfft2(F * H[:, : F.shape[1]], s=(fh, fw))[:ph, :pw]
    return out[pad:pad + h, pad:pad + w].astype(np.float32)


def _box_filter(img: np.ndarray, r: int) -> np.ndarray:
    """半径 r 的均值滤波（积分图实现，边界按反射）。"""
    if r <= 0:
        return img.astype(np.float32)
    img = np.asarray(img, dtype=np.float32)
    p = np.pad(img, ((r + 1, r), (r + 1, r)), mode="reflect")
    ii = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    s = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    return (s / float(k * k)).astype(np.float32)


def guided_filter(guide: np.ndarray, src: np.ndarray, radius: int = 4, eps: float = 1e-3) -> np.ndarray:
    """灰度引导滤波：以 guide 的边缘结构平滑 src。"""
    g = np.asarray(guide, dtype=np.float32)
    p = np.asarray(src, dtype=np.float32)
    m_g = _box_filter(g, radius)
    m_p = _box_filter(p, radius)
    cov = _box_filter(g * p, radius) - m_g * m_p
    var = _box_filter(g * g, radius) - m_g * m_g
    a = cov / (var + eps)
    b = m_p - a * m_g
    return (_box_filter(a, radius) * g + _box_filter(b, radius)).astype(np.float32)


def median_filter(img: np.ndarray, size: int = 3) -> np.ndarray:
    """方形中值滤波（size 必须为奇数，numpy partition 实现）。"""
    if size <= 1:
        return img.astype(np.float32)
    r = size // 2
    p = np.pad(np.asarray(img, dtype=np.float32), r, mode="reflect")
    h, w = img.shape
    stack = np.empty((size * size, h, w), dtype=np.float32)
    k = 0
    for dy in range(size):
        for dx in range(size):
            stack[k] = p[dy:dy + h, dx:dx + w]
            k += 1
    mid = (size * size) // 2
    return np.partition(stack, kth=mid, axis=0)[mid]


def radial_scale_image(img: np.ndarray, scale: float) -> np.ndarray:
    """以图像中心为光轴的径向缩放（双线性采样），用于模拟/消除横向色差。"""
    img = np.asarray(img, dtype=np.float32)
    if abs(scale - 1.0) < 1e-6:
        return img.copy()
    h, w = img.shape
    cy, cx = (h - 1) * 0.5, (w - 1) * 0.5
    inv = 1.0 / scale
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # 目标坐标 -> 源坐标
    sy = cy + (yy - cy) * inv
    sx = cx + (xx - cx) * inv
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    fx = (sx - x0).astype(np.float32)
    fy = (sy - y0).astype(np.float32)
    x0 = np.clip(x0, 0, w - 2)
    y0 = np.clip(y0, 0, h - 2)
    x1 = x0 + 1
    y1 = y0 + 1
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bot = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return np.clip(top * (1 - fy) + bot * fy, 0.0, 1.0).astype(np.float32)


def turbo_lut(n: int = 256) -> np.ndarray:
    """Google Turbo 色表的紧凑多项式近似。返回 (n,3) float32。"""
    t = np.linspace(0.0, 1.0, n, dtype=np.float64)
    r = 0.13572138 + t * (4.61539260 + t * (-42.66032258 + t * (132.13108234 + t * (-152.94239396 + t * 59.28637943))))
    g = 0.09140261 + t * (2.19418839 + t * (4.84296658 + t * (-14.18503333 + t * (4.27729857 + t * 2.82956604))))
    b = 0.10667330 + t * (12.64194608 + t * (-60.58204836 + t * (110.36276771 + t * (-89.90310912 + t * 27.34824973))))
    rgb = np.stack([r, g, b], axis=1).clip(0.0, 1.0)
    return rgb.astype(np.float32)


_TURBO = turbo_lut(256)


def colorize(u: np.ndarray) -> np.ndarray:
    """[0,1] -> (h,w,3) uint8 turbo 伪彩。"""
    idx = np.clip(u, 0.0, 1.0) * 255.0
    i0 = np.floor(idx).astype(np.int32)
    i1 = np.minimum(i0 + 1, 255)
    f = (idx - i0)[..., None]
    rgb = _TURBO[i0] * (1 - f) + _TURBO[i1] * f
    return (rgb * 255.0 + 0.5).astype(np.uint8)


def hillshade(depth: np.ndarray, edof: np.ndarray, pixel_um: float,
              azim_deg: float = 315.0, elev_deg: float = 42.0,
              z_scale: float = 6.0) -> np.ndarray:
    """山体阴影式 3D 预览（无需 matplotlib）。"""
    gy, gx = np.gradient(depth * z_scale, pixel_um)
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    lx, ly, lz = math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)
    nx, ny, nz = -gx, -gy, np.ones_like(gx) / max(pixel_um, 1e-6)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    shade = np.clip((nx * lx + ny * ly + nz * lz) / norm, 0.0, 1.0)
    dn = (depth - np.percentile(depth, 1)) / max(np.percentile(depth, 99) - np.percentile(depth, 1), 1e-6)
    base = _TURBO[(np.clip(dn, 0.0, 1.0) * 255.0).astype(np.int32)]
    tex = 0.55 + 0.45 * np.clip(edof, 0, 1)[..., None]
    return (base * tex * (0.35 + 0.85 * shade[..., None])).clip(0, 1)


# ---------------------------------------------------------------------------
# 1. 光学与相机参数
# ---------------------------------------------------------------------------


@dataclass
class V3Config:
    na: float = 0.44
    mag: float = 19.6
    pixel_um: float = 2.9
    roi: int = 960
    lateral_ca_ratio: float = 0.03
    band_nm: tuple = (459.0, 478.0, 500.0, 524.0, 551.0, 584.0, 626.0)
    # 深度算法
    z_step_um: float = 1.0
    n_scales: int = 3
    gf_radius: int = 5
    gf_eps: float = 2e-3
    conf_low: float = 0.18
    conf_exclude_um: float = 10.0
    step_guard_um: float = 8.0
    # 离焦模糊的物理上限：超过约 24 px 后实际成像系统的离焦核不再随 |dz| 增大
    # （照明锥被物镜光阑/视场渐晕截断）。数据生成端亦按此截断，
    # 若反演模板不截断，远端通道的模板 σ 会偏大 → 深度系统性地在通道间偏置。
    sigma_cap_px: float = 24.0
    # 带通能量的噪声底百分位（用于从焦点能量中扣除与结构无关的噪声项）
    noise_floor_pct: float = 45.0

    @property
    def obj_pixel_um(self) -> float:
        return self.pixel_um / self.mag

    @property
    def n_channels(self) -> int:
        return len(self.band_nm)


@dataclass
class ChannelSpec:
    idx: int
    lam_center: float
    z_center: float
    mag_scale: float

    @property
    def name(self) -> str:
        return f"CH{self.idx + 1}"


def load_channels(csv_path: Path, cfg: V3Config, mode: str = "design") -> list[ChannelSpec]:
    lam, z = [], []
    if csv_path and csv_path.exists():
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            for row in csv.reader(f):
                if len(row) < 2:
                    continue
                try:
                    lam.append(float(row[0]) * 1000.0)
                    z.append(float(row[1]))
                except ValueError:
                    continue
    if len(lam) < 2:
        lam = [450.0, 459.0, 479.0, 500.0, 524.0, 551.0, 583.0, 624.0, 650.0]
        z = [-130.0, -114.5, -86.0, -57.5, -29.0, -1.0, 27.5, 56.0, 69.0]
    la = np.asarray(lam, dtype=np.float64)
    za = np.asarray(z, dtype=np.float64)
    order = np.argsort(za)
    za, la = za[order], la[order]

    lam_mid = 0.5 * (cfg.band_nm[0] + cfg.band_nm[-1])
    lam_span = max(cfg.band_nm[-1] - cfg.band_nm[0], 1e-6)

    chans: list[ChannelSpec] = []
    if mode == "bin":
        # —— 旧行为：把轴向区间等分 7 段，再插值出「波段中心」，焦面用段中点 ——
        e = np.linspace(za[0], za[-1], cfg.n_channels + 1)
        for i in range(cfg.n_channels):
            z0, z1 = float(e[i]), float(e[i + 1])
            lc = float(np.interp(0.5 * (z0 + z1), za, la))
            sc = 1.0 + cfg.lateral_ca_ratio * ((lc - lam_mid) / lam_span)
            chans.append(ChannelSpec(i, lc, 0.5 * (z0 + z1), sc))
    else:
        # —— 正确行为：以设计波长为通道中心，焦面由 Zemax 曲线在中心波长处取值 ——
        for i, lc in enumerate(cfg.band_nm):
            zc = float(np.interp(lc, la, za))
            sc = 1.0 + cfg.lateral_ca_ratio * ((lc - lam_mid) / lam_span)
            chans.append(ChannelSpec(i, float(lc), zc, sc))
    return chans


def psf_sigma_px(defocus_um: float, cfg: V3Config, pixel_um: Optional[float] = None) -> float:
    """衍射 + 几何离焦的高斯等效 σ（像素），按 cfg.sigma_cap_px 截断。"""
    p = pixel_um if pixel_um else cfg.obj_pixel_um
    s_diff = (0.21 * 0.55 / cfg.na) / p
    s_def = (0.32 * cfg.na * abs(defocus_um)) / p
    return float(min(math.hypot(s_diff, s_def), cfg.sigma_cap_px))


# ---------------------------------------------------------------------------
# 2. 读图 / 写图
# ---------------------------------------------------------------------------


def read_gray_float(path: Path) -> np.ndarray:
    im = Image.open(path)
    arr = np.asarray(im)
    if arr.ndim == 3:
        arr = arr[..., :3].mean(axis=2)
    arr = arr.astype(np.float32)
    mx = float(arr.max())
    if mx > 255.0:
        arr = arr / (4095.0 if mx <= 4095.0 else 65535.0)
    elif mx > 1.0:
        arr = arr / 255.0
    return np.clip(arr, 0.0, 1.0)


_NAT = re.compile(r"(\d+)")


def _natkey(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in _NAT.split(p.name)]


def load_input_images(input_dir: Path, n: int = 7) -> tuple[np.ndarray, list[str]]:
    exts = {".png", ".tif", ".tiff", ".bmp", ".jpg", ".jpeg"}
    files = [p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in exts]
    ch_files = [p for p in files if re.match(r"^ch\d+", p.name, re.I)]
    pool = ch_files if len(ch_files) >= n else files
    pool = sorted(pool, key=_natkey)[:n]
    if len(pool) < n:
        raise FileNotFoundError(f"{input_dir} 中只找到 {len(pool)} 张图，需要 {n} 张")
    imgs = [read_gray_float(p) for p in pool]
    shape = imgs[0].shape
    for i, im in enumerate(imgs):
        if im.shape != shape:
            raise ValueError(f"尺寸不一致: {pool[i].name} {im.shape} != {shape}")
    return np.stack(imgs, 0), [p.name for p in pool]


def save_png_u16(path: Path, arr: np.ndarray) -> None:
    a = np.clip(np.asarray(arr, dtype=np.float32), 0.0, 1.0)
    Image.fromarray((a * 65535.0 + 0.5).astype(np.uint16)).save(path)


def save_tif_f32(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(np.asarray(arr, dtype=np.float32)).save(path)


# ---------------------------------------------------------------------------
# 3. 预处理：逐通道稳健归一化 + 横向色差配准
# ---------------------------------------------------------------------------


def robust_norm(img: np.ndarray, lo_p: float = 2.0, hi_p: float = 99.5) -> np.ndarray:
    lo = float(np.percentile(img, lo_p))
    hi = float(np.percentile(img, hi_p))
    if hi - lo < 1e-5:
        hi = lo + 1e-5
    return np.clip((img - lo) / (hi - lo), 0.0, 1.0).astype(np.float32)


def preprocess(raw: np.ndarray, chans: list[ChannelSpec]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    返回 (physical, measured, focus_in)：
      physical  保留通道间真实亮度关系、已做横向色差配准（用于 EDOF 融合）
      measured  在 physical 上逐通道稳健归一（用于融合权重的乘性贴图）
      focus_in  直接在**未重采样**的原帧上逐通道稳健归一（专供焦点测度使用）

    为什么要单独给聚焦测度留一份：横向色差配准要做亚像素重采样，插值本身会带来
    约 0.3 px 的高斯模糊，哪个通道是「基准通道」哪个就最不模糊，焦点测度会系统性
    偏向它（实测 CH4 的焦点能量被抬高 2.5 倍，深度图 85% 像素误落到 CH4）。
    """
    ref = chans[len(chans) // 2].mag_scale
    physical = np.empty_like(raw, dtype=np.float32)
    for i, c in enumerate(chans):
        physical[i] = radial_scale_image(raw[i], ref / c.mag_scale)
    measured = np.stack([robust_norm(x) for x in physical], 0)
    # 焦点测度用「整栈统一标量」归一，保留通道间真实对比度：
    # 若逐通道各自拉伸，失焦通道噪声会被放大成假清晰（实测会导致深度整体偏向个别通道）。
    hi = float(np.percentile(raw, 99.5))
    focus_in = (raw / max(hi, 1e-6)).astype(np.float32)
    return physical, measured, focus_in


# ---------------------------------------------------------------------------
# 4. 焦点测度 + PSF 模板表
# ---------------------------------------------------------------------------


def focus_stack(measured: np.ndarray, cfg: V3Config) -> np.ndarray:
    """
    多尺度带通能量：F = Σ_s smooth( (I - G_s I)² )
    对高斯模糊图像，E[F] ≈ Σ_s c_s/(σ_img² + s²)，与深度模板同构，因此模板匹配有物理依据。
    """
    n = measured.shape[0]
    out = np.empty_like(measured, dtype=np.float32)
    scales = [1.5, 3.0, 6.0][: cfg.n_scales]
    for i in range(n):
        img = measured[i]
        acc = np.zeros_like(img, dtype=np.float32)
        for s in scales:
            band = img - gaussian_blur(img, s)
            acc += gaussian_blur(band * band, 2.0)
        out[i] = acc
    return out


def model_template(chans: list[ChannelSpec], cfg: V3Config, z_grid: np.ndarray,
                   pixel_um: Optional[float] = None) -> np.ndarray:
    """(n_z, n_ch) 归一化响应模板：R_i(z)=Σ_s 1/(σ_i(z)²+s²)。"""
    scales = [1.5, 3.0, 6.0][: cfg.n_scales]
    nz, nc = z_grid.size, len(chans)
    T = np.empty((nz, nc), dtype=np.float32)
    for k, z in enumerate(z_grid):
        for i, c in enumerate(chans):
            s = psf_sigma_px(z - c.z_center, cfg, pixel_um)
            T[k, i] = sum(1.0 / (s * s + sc * sc) for sc in scales)
    T /= T.sum(axis=1, keepdims=True) + 1e-12
    return T


# ---------------------------------------------------------------------------
# 5. 深度反演（模板匹配 + 亚微米细化 + 置信度）
# ---------------------------------------------------------------------------


def estimate_depth(fs: np.ndarray, chans: list[ChannelSpec], cfg: V3Config,
                   pixel_um: Optional[float] = None, tile: int = 160):
    """返回 depth_um, conf, cost_min, z_grid。fs: (n_ch,h,w) 焦点栈。"""
    nc, h, w = fs.shape
    # 减噪底：每个通道的带通能量都含一个「与结构无关的噪声底」，各通道噪声独立，
    # 若不扣除，纯噪声也会给出一个稀疏的焦点向量（实测背景区 p 全在 0.13~0.15、
    # 跨通道相对对比度仍达 0.4，任何只看相对量的置信度都会把背景误判为可解）。
    floors = np.array([float(np.percentile(fs[i], cfg.noise_floor_pct)) for i in range(nc)],
                      dtype=np.float32)[:, None, None]
    fs = np.maximum(fs - floors, 0.0)
    f_sum = fs.sum(axis=0) + 1e-9
    p = fs / f_sum                       # 归一化焦点向量（消除纹理强度影响）
    p = np.sqrt(np.maximum(p, 1e-12))    # Hellinger 域

    z_grid = np.arange(chans[0].z_center - 1.0, chans[-1].z_center + 1.0 + 1e-6,
                       cfg.z_step_um, dtype=np.float64)
    T = np.sqrt(model_template(chans, cfg, z_grid, pixel_um))  # (nz,nc)

    nz = z_grid.size
    cost = np.empty((h, w), dtype=np.float32)
    best = np.empty((h, w), dtype=np.int32)
    c1 = np.empty((h, w), dtype=np.float32)
    c2 = np.empty((h, w), dtype=np.float32)

    zsep = max(int(round(cfg.conf_exclude_um / cfg.z_step_um)), 1)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            y1, x1 = min(y0 + tile, h), min(x0 + tile, w)
            blk = p[:, y0:y1, x0:x1].reshape(nc, -1)                    # (nc,N)
            # cost[z,n] = Σ_i (sqrt(p_i) - sqrt(T_zi))² = 1 + 1 - 2 Σ sqrt(p)sqrt(T)
            sim = T @ blk                                                # (nz,N)
            cc = 2.0 - 2.0 * sim                                         # (nz,N)
            cnt_pix = cc.shape[1]
            cols = np.arange(cnt_pix)
            b = np.argmin(cc, axis=0)
            cc_min = cc[b, cols]
            # 次优谷：排除最优点 ±zsep
            mask = np.ones((nz, cnt_pix), dtype=bool)
            for d in range(-zsep, zsep + 1):
                idx = np.clip(b + d, 0, nz - 1)
                mask[idx, cols] = False
            cc2 = np.where(mask, cc, np.inf).min(axis=0)
            n = y1 - y0
            m = x1 - x0
            cost[y0:y1, x0:x1] = cc_min.reshape(n, m)
            best[y0:y1, x0:x1] = b.reshape(n, m)
            c1[y0:y1, x0:x1] = cc_min.reshape(n, m)
            c2[y0:y1, x0:x1] = cc2.reshape(n, m)

    # 局部抛物线细化
    depth = z_grid[best].astype(np.float64)
    inner = (best > 0) & (best < nz - 1)
    if np.any(inner):
        bi = best[inner]
        yk, xk = np.nonzero(inner)
        # 取相邻 z 的代价：重新计算该点三条代价
        blk = p[:, yk, xk]                                     # (nc,M)
        bT = blk.T                                             # (M,nc)
        cmm = 2.0 - 2.0 * (bT * T[bi - 1]).sum(axis=1)
        c00 = 2.0 - 2.0 * (bT * T[bi]).sum(axis=1)
        cpp = 2.0 - 2.0 * (bT * T[bi + 1]).sum(axis=1)
        den = (cmm - 2.0 * c00 + cpp)
        with np.errstate(divide="ignore", invalid="ignore"):
            delta = np.where(np.abs(den) > 1e-9, 0.5 * (cmm - cpp) / den, 0.0)
        delta = np.nan_to_num(delta, nan=0.0, posinf=0.0, neginf=0.0)
        delta = np.clip(delta, -0.5, 0.5)
        depth[inner] = z_grid[bi] + delta * cfg.z_step_um

    # 置信度：代价裕度 × 结构强度（fs 已减噪底，f_sum 即「真实结构能量」）
    margin = (c2 - c1) / (np.abs(c1) + 1e-6)
    margin = np.clip(margin / 0.35, 0.0, 1.0)
    tex = f_sum / (float(np.percentile(f_sum, 99.0)) + 1e-9)
    tex = np.clip((tex - 0.02) / 0.20, 0.0, 1.0)
    conf = (margin ** 0.5) * (tex ** 1.0)
    return depth.astype(np.float32), conf.astype(np.float32), c1, z_grid, fs.astype(np.float32)


# ---------------------------------------------------------------------------
# 6. 深度后处理（引导滤波 + 台阶禁跨）
# ---------------------------------------------------------------------------


def harmonic_fill(depth: np.ndarray, valid: np.ndarray, iters: int = 220) -> np.ndarray:
    """
    调和补全（Laplace 膜插值）替代 push-pull：
    push-pull 在粗层用盒滤波平均，会在无纹理区留下「大色块」；调和插值求的是
    div(grad d)=0 的膜解，从有效像素平滑延展出去，不会产生块状伪影。
    用 Jacobi 迭代（每次是 5 点均值），在 1/4 分辨率上做主力迭代，再回到全分辨率收敛。
    """
    h, w = depth.shape
    d = depth.astype(np.float32).copy()
    m = valid.astype(np.float32)
    if m.sum() < 16:
        d[~valid] = float(np.median(d[valid])) if valid.any() else 0.0
        return d

    # 1/4 分辨率：有效值用覆盖率加权的均值初始化（保留整体面形）
    k = 4
    h4, w4 = h // k, w // k
    d4 = _box_filter(d * m, k)[::k, ::k][:h4, :w4]
    m4 = _box_filter(m, k)[::k, ::k][:h4, :w4]
    d4 = np.where(m4 > 1e-3, d4 / np.maximum(m4, 1e-6), 0.0)
    v4 = m4 > 1e-3
    for _ in range(iters):
        avg = 0.25 * (np.roll(d4, 1, 0) + np.roll(d4, -1, 0)
                      + np.roll(d4, 1, 1) + np.roll(d4, -1, 1))
        d4 = np.where(v4, d4, avg)
    up = np.repeat(np.repeat(d4, k, axis=0), k, axis=1)[:h, :w]
    d = np.where(valid, d, up).astype(np.float32)
    # 全分辨率小步收敛（只动无效点）
    for _ in range(30):
        avg = 0.25 * (np.roll(d, 1, 0) + np.roll(d, -1, 0)
                      + np.roll(d, 1, 1) + np.roll(d, -1, 1))
        d = np.where(valid, d, avg).astype(np.float32)
    return d


def pushpull_fill(img: np.ndarray, weight: np.ndarray, levels: int = 6) -> np.ndarray:
    """
    Push-pull 背景补全（金字塔加权插值）：
    先逐级下采样把稀疏可信深度压成低分辨率「大致面形」，再逐级上采样回填空洞，
    使无纹理背景得到平滑延展，而不是各点跳到不同的远端通道。
    """
    pyr = [(img.astype(np.float32) * weight, weight.astype(np.float32))]
    for _ in range(levels):
        i, w = pyr[-1]
        if min(i.shape) <= 4:
            break
        i2 = _box_filter(i, 1)[::2, ::2]
        w2 = _box_filter(w, 1)[::2, ::2]
        pyr.append((i2, w2))
    filled = pyr[-1][0] / np.maximum(pyr[-1][1], 1e-6)
    for lvl in range(len(pyr) - 2, -1, -1):
        i, w = pyr[lvl]
        up = np.repeat(np.repeat(filled, 2, axis=0), 2, axis=1)[:i.shape[0], :i.shape[1]]
        m = w > 1e-3
        filled = np.where(m, i / np.maximum(w, 1e-6), up)
    return filled.astype(np.float32)


def refine_depth(depth: np.ndarray, conf: np.ndarray, guide: np.ndarray,
                 cfg: V3Config) -> np.ndarray:
    valid = conf > cfg.conf_low
    vw = valid.astype(np.float32)
    # 1) 可信像素先做 3×3 中值去孤立点，再用调和膜插值延展到无纹理区
    d0 = median_filter(depth, 3)
    bg = harmonic_fill(d0, valid)
    d = np.where(valid, d0, bg)
    # 2) 引导滤波（EDOF 为引导）细化，但 |Δ|>台阶阈值处保留原值，避免台阶被抹圆
    gf = guided_filter(guide, d, cfg.gf_radius, cfg.gf_eps)
    step = np.abs(d - gf) > cfg.step_guard_um
    out = np.where(step, d, gf)
    # 3) 背景区（低置信度）额外平滑，避免 3D 视图出现大片噪声
    bg_smooth = gaussian_blur(out, 3.0)
    out = np.where(valid, out, 0.35 * out + 0.65 * bg_smooth)
    out = gaussian_blur(out, 0.7)
    lo, hi = float(np.percentile(out, 0.2)), float(np.percentile(out, 99.8))
    return np.clip(out, lo, hi).astype(np.float32)


# ---------------------------------------------------------------------------
# 7. EDOF 融合 + 多光谱真彩
# ---------------------------------------------------------------------------


def fuse_edof(measured: np.ndarray, physical: np.ndarray, fs: np.ndarray,
              guide_hint: Optional[np.ndarray], cfg: V3Config) -> np.ndarray:
    """
    EDOF 融合：权重 = 归一化焦点能量²（而非 4 次幂），并先做一次 2 px 平滑 +
    引导滤波细化。4 次幂会把焦点能量的噪声放大成「黑白麻点」（亮点取自噪声大的通道），
    实测在 960² 视场上表现为满图细刺。
    """
    nc = fs.shape[0]
    wn = np.empty_like(fs, dtype=np.float32)
    for i in range(nc):
        hi = float(np.percentile(fs[i], 99.0))
        w = np.clip(fs[i] / max(hi, 1e-9), 0.0, 1.0)
        wn[i] = gaussian_blur(w * w, 2.0)
    wn += 1e-6
    wn /= wn.sum(axis=0, keepdims=True)
    if guide_hint is not None:
        for _ in range(2):
            refined = np.empty_like(wn)
            for i in range(nc):
                refined[i] = guided_filter(guide_hint, wn[i], 4, 1e-3)
            refined = np.clip(refined, 0.0, None) + 1e-6
            refined /= refined.sum(axis=0, keepdims=True)
            wn = refined
    return np.clip(np.sum(measured * wn, axis=0), 0.0, 1.0).astype(np.float32)


_CIE = np.array([
    # λ, x̄, ȳ, z̄  (CIE 1931 2° 粗略采样，5 nm 间隔)
    [450, 0.3362, 0.0380, 1.7721], [460, 0.2908, 0.0600, 1.6692],
    [470, 0.1954, 0.0910, 1.2876], [480, 0.0956, 0.1390, 0.8129],
    [490, 0.0320, 0.2080, 0.4652], [500, 0.0049, 0.3230, 0.2720],
    [510, 0.0093, 0.5030, 0.1582], [520, 0.0633, 0.7100, 0.0782],
    [530, 0.1655, 0.8620, 0.0422], [540, 0.2904, 0.9540, 0.0203],
    [550, 0.4334, 0.9950, 0.0087], [560, 0.5945, 0.9950, 0.0039],
    [570, 0.7621, 0.9520, 0.0021], [580, 0.9163, 0.8700, 0.0017],
    [590, 1.0263, 0.7570, 0.0011], [600, 1.0622, 0.6310, 0.0008],
    [610, 1.0026, 0.5030, 0.0003], [620, 0.8544, 0.3810, 0.0002],
    [630, 0.6424, 0.2650, 0.0000], [640, 0.4479, 0.1750, 0.0000],
    [650, 0.2835, 0.1070, 0.0000],
], dtype=np.float64)


def multispectral_color(measured: np.ndarray, chans: list[ChannelSpec]) -> np.ndarray:
    """7 个窄带辐照度 → CIE XYZ（7 点求积）→ sRGB。返回 (h,w,3) float32。"""
    nc, h, w = measured.shape
    lam = np.array([c.lam_center for c in chans])
    M = np.empty((3, nc), dtype=np.float64)
    for i, lc in enumerate(lam):
        M[:, i] = [np.interp(lc, _CIE[:, 0], _CIE[:, k]) for k in (1, 2, 3)]
    M *= (1.0 / 106.86) * (lam[-1] - lam[0]) / max(nc - 1, 1)   # 归一化（积分近似）
    xyz = np.einsum("ij,jhw->ihw", M, measured.astype(np.float64))
    xyz *= 1.0 / (float(np.percentile(xyz[1], 99.5)) + 1e-9)
    R = np.array([[3.2406, -1.5372, -0.4986],
                  [-0.9689, 1.8758, 0.0415],
                  [0.0557, -0.2040, 1.0570]], dtype=np.float64)
    rgb = np.einsum("ij,jhw->ihw", R, xyz)
    rgb = np.clip(rgb, 0.0, None)
    rgb = rgb / (1.0 + rgb)          # Reinhard 软压缩，避免高光死白
    rgb = np.clip(rgb / (float(np.percentile(rgb, 99.0)) + 1e-9), 0.0, 1.0)
    srgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    return np.clip(np.transpose(srgb, (1, 2, 0)), 0, 1).astype(np.float32)


# ---------------------------------------------------------------------------
# 8. 导出
# ---------------------------------------------------------------------------


def write_ply_binary(path: Path, edof: np.ndarray, depth: np.ndarray, pixel_um: float,
                     step: int = 2, z_jump_um: float = 35.0) -> tuple[int, int]:
    d = depth[::step, ::step].astype(np.float32)
    e = np.clip(edof[::step, ::step], 0, 1)
    gh, gw = d.shape
    dx = pixel_um * step
    yy, xx = np.mgrid[0:gh, 0:gw]
    verts = np.empty((gh * gw, 6), dtype=np.float32)
    verts[:, 0] = (xx * dx).ravel()
    verts[:, 1] = (yy * dx).ravel()
    verts[:, 2] = d.ravel()
    g = (e.ravel() * 255).astype(np.float32)
    verts[:, 3] = g
    verts[:, 4] = g
    verts[:, 5] = g

    idx = np.arange(gh * gw, dtype=np.int32).reshape(gh, gw)
    v00, v01 = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
    v10, v11 = idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
    z = verts[:, 2]
    z00, z01, z10, z11 = z[v00], z[v01], z[v10], z[v11]
    ok1 = (np.abs(z00 - z01) < z_jump_um) & (np.abs(z00 - z10) < z_jump_um) & (np.abs(z01 - z10) < z_jump_um)
    ok2 = (np.abs(z11 - z01) < z_jump_um) & (np.abs(z11 - z10) < z_jump_um) & (np.abs(z01 - z10) < z_jump_um)
    faces = np.concatenate([
        np.stack([v00[ok1], v10[ok1], v01[ok1]], 1),
        np.stack([v01[ok2], v10[ok2], v11[ok2]], 1),
    ], 0).astype(np.int32)

    with open(path, "wb") as f:
        f.write(b"ply\nformat binary_little_endian 1.0\n")
        f.write(f"element vertex {len(verts)}\n".encode())
        f.write(b"property float x\nproperty float y\nproperty float z\n")
        f.write(b"property uchar red\nproperty uchar green\nproperty uchar blue\n")
        f.write(f"element face {len(faces)}\n".encode())
        f.write(b"property list uchar int vertex_indices\nend_header\n")
        # 顶点记录 = 3×float32(xyz) + 3×uint8(rgb) = 15 字节
        for i in range(0, len(verts), 65536):
            chunk = verts[i:i + 65536]
            f.write(np.ascontiguousarray(chunk[:, :3], dtype="<f4").tobytes())
            f.write(np.ascontiguousarray(chunk[:, 3:].astype(np.uint8)).tobytes())
        # 面记录 = 1×uint8(计数) + 3×int32(索引) = 13 字节
        cnt = np.full((len(faces), 1), 3, dtype=np.uint8)
        idx_bytes = np.ascontiguousarray(faces.astype("<i4")).view(np.uint8).reshape(len(faces), 12)
        rec = np.hstack([cnt, idx_bytes])
        for i in range(0, len(faces), 65536):
            f.write(np.ascontiguousarray(rec[i:i + 65536]).tobytes())
    return len(verts), len(faces)


_FONT_CANDIDATES = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]


def _font(size: int):
    for p in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def montage(raw: np.ndarray, edof: np.ndarray, depth: np.ndarray, conf: np.ndarray,
            color_img: np.ndarray, shade: np.ndarray, chans: list[ChannelSpec],
            cfg: V3Config, title: str) -> Image.Image:
    h, w = edof.shape
    th = 300
    tw = int(round(w * th / h))
    pad, top = 12, 46
    n_top = cfg.n_channels
    W = max(tw * 4 + pad * 5, tw * n_top + pad * (n_top + 1), tw * 4 + pad * 5)
    H = top + th + pad + th + pad * 3
    canvas = Image.new("RGB", (W, H), (250, 250, 250))
    dr = ImageDraw.Draw(canvas)
    fnt = _font(16)
    fnt_s = _font(14)

    def put(img, x, y, label):
        tile = Image.fromarray(np.clip(img * 255 if img.dtype != np.uint8 else img, 0, 255).astype(np.uint8))
        tile = tile.resize((tw, th), Image.LANCZOS)
        canvas.paste(tile, (x, y))
        dr.text((x + 4, y + 4), label, fill=(20, 20, 20), font=fnt_s)

    x = pad
    for i, c in enumerate(chans[:n_top]):
        put(np.stack([raw[i]] * 3, -1) if raw[i].ndim == 2 else raw[i],
            x, top, f"{c.name} {c.lam_center:.0f}nm @ {c.z_center:+.0f}µm")
        x += tw + pad
    y2 = top + th + pad + 22
    x = pad
    put(np.stack([edof] * 3, -1), x, y2, "EDOF")
    x += tw + pad
    # 深度伪彩用「通道焦面范围」固定标尺，而不是本图百分位，
    # 这样不同视场、与真值图之间颜色可比。
    z_lo = chans[0].z_center
    z_hi = chans[-1].z_center
    dn = (depth - z_lo) / max(z_hi - z_lo, 1e-6)
    rgb_d = colorize(dn).astype(np.float32) / 255.0
    # 置信度不足的像素不显示伪彩（改画灰），避免把「填出来的深度」当成测得值
    gray = np.repeat((0.72 + 0.28 * np.clip(edof, 0, 1))[..., None], 3, axis=2)
    show = conf >= cfg.conf_low
    rgb_d = np.where(show[..., None], rgb_d, gray)
    put(rgb_d, x, y2, f"Depth (µm) {z_lo:.0f}~{z_hi:.0f} 灰=不可解")
    x += tw + pad
    put(colorize(np.clip(conf, 0, 1)), x, y2, "Confidence")
    x += tw + pad
    put(shade, x, y2, "3D hillshade")
    dr.text((pad, 10), title, fill=(10, 10, 10), font=fnt)
    return canvas


# ---------------------------------------------------------------------------
# 9. 主流水线
# ---------------------------------------------------------------------------


def reconstruct(raw: np.ndarray, chans: list[ChannelSpec], cfg: V3Config,
                pixel_um: Optional[float] = None) -> dict:
    t0 = time.time()
    physical, measured, focus_in = preprocess(raw, chans)
    fs = focus_stack(focus_in, cfg)
    guide = np.clip(measured.mean(axis=0), 0, 1)
    depth, conf, cost, z_grid, fs_clean = estimate_depth(fs, chans, cfg, pixel_um=pixel_um)
    edof = fuse_edof(measured, physical, fs_clean, guide, cfg)
    depth = refine_depth(depth, conf, edof, cfg)
    valid = (conf > cfg.conf_low).astype(np.uint8)
    color_img = multispectral_color(measured, chans)
    shade = hillshade(depth, edof, cfg.obj_pixel_um)
    return dict(physical=physical, measured=measured, focus=fs, edof=edof,
                depth=depth, conf=conf, valid=valid, cost=cost, z_grid=z_grid,
                color=color_img, shade=shade, elapsed=time.time() - t0)


def build_demo(size: int = 512, seed: int = 42):
    """仿真样品：台阶 + 沟槽 + 圆台 + 斜面，返回 (灰度高光谱基准, 深度真值)。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    xn, yn = xx / size, yy / size
    tex = (0.50 + 0.12 * np.sin(2 * np.pi * 24 * xn) + 0.11 * np.sin(2 * np.pi * 29 * yn)
           + 0.07 * np.sin(2 * np.pi * 41 * (xn + yn)) + 0.06 * np.cos(2 * np.pi * 53 * (xn - 0.7 * yn)))
    tex = np.clip(tex + gaussian_blur(rng.normal(0, 0.18, (size, size)).astype(np.float32), 1.0), 0.08, 0.95)
    depth = np.full((size, size), -85.0, dtype=np.float32)
    depth[int(0.12 * size):int(0.45 * size), int(0.10 * size):int(0.42 * size)] = 45.0
    depth[int(0.12 * size):int(0.42 * size), int(0.52 * size):int(0.88 * size)] = 15.0
    depth[int(0.22 * size):int(0.32 * size), int(0.58 * size):int(0.82 * size)] = -35.0
    r2 = (xx - 0.28 * size) ** 2 + (yy - 0.74 * size) ** 2
    depth[r2 <= (0.15 * size) ** 2] = -15.0
    x0, x1 = int(0.52 * size), int(0.90 * size)
    y0, y1 = int(0.54 * size), int(0.88 * size)
    depth[y0:y1, x0:x1] = np.linspace(-65.0, 55.0, x1 - x0, dtype=np.float32)[None, :]
    return tex.astype(np.float32), depth


def simulate(tex: np.ndarray, depth: np.ndarray, chans: list[ChannelSpec],
             cfg: V3Config, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    h, w = tex.shape
    px = cfg.obj_pixel_um * (cfg.roi / float(h))
    depth_q = np.round(depth / 2.0) * 2.0
    uniq = np.unique(depth_q)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    frames = np.zeros((len(chans), h, w), dtype=np.float32)
    for c in chans:
        acc = np.zeros((h, w), dtype=np.float32)
        subs = np.linspace(c.z_center - 0.3 * abs(cfg.band_nm[1] - cfg.band_nm[0]) * 0, c.z_center, 1)
        for z_f in subs:
            layer = np.zeros((h, w), dtype=np.float32)
            for dv in uniq:
                sig = min(psf_sigma_px(float(dv - z_f), cfg, px), 24.0)
                bl = gaussian_blur(tex, sig)
                m = depth_q == dv
                layer[m] = bl[m]
            acc += layer / len(subs)
        img = radial_scale_image(acc, c.mag_scale)
        img = img * (0.94 + 0.06 * xx / w) + rng.normal(0.0, 0.005, (h, w)).astype(np.float32)
        frames[c.idx] = np.clip(img, 0, 1)
    return frames


def evaluate(depth: np.ndarray, gt: np.ndarray, conf: np.ndarray, cfg: V3Config) -> dict:
    err = depth - gt
    valid = conf > cfg.conf_low
    m = dict(
        mae_um=float(np.mean(np.abs(err))),
        rmse_um=float(np.sqrt(np.mean(err ** 2))),
        bias_um=float(np.mean(err)),
        p95_um=float(np.percentile(np.abs(err), 95)),
        bad_gt_3um=float(np.mean(np.abs(err) > 3.0)),
        bad_gt_10um=float(np.mean(np.abs(err) > 10.0)),
        valid_ratio=float(np.mean(valid)),
    )
    if valid.sum() > 0:
        m["mae_valid_um"] = float(np.mean(np.abs(err[valid])))
    return m


def main() -> int:
    ap = argparse.ArgumentParser(description="七色超景深重建 v2（模板匹配 DFD + 引导滤波 + 多光谱真彩）")
    ap.add_argument("--input-dir", default="", help="含 CH1..CH7 的文件夹；留空则跑内置仿真")
    ap.add_argument("--output-dir", default="")
    ap.add_argument("--curve-csv", default="")
    ap.add_argument("--demo-size", type=int, default=512)
    ap.add_argument("--channel-mode", choices=["design", "bin"], default="design",
                    help="design=按设计波长取焦面（推荐）；bin=复现旧版等分 z 区间的行为")
    ap.add_argument("--no-ca-fix", action="store_true")
    ap.add_argument("--gt-depth", default="", help="深度真值图，用于计算 MAE/RMSE")
    ap.add_argument("--gt-encoding", default="256:-114.5",
                    help="uint16 真值解码 depth=v/scale+offset，形如 256:-114.5")
    ap.add_argument("--save-color", action="store_true", default=True)
    args = ap.parse_args()

    base = Path(__file__).resolve().parent
    out = Path(args.output_dir) if args.output_dir else (base / "output_v2")
    out.mkdir(parents=True, exist_ok=True)
    curve = Path(args.curve_csv) if args.curve_csv else (base / "zemax_axial_curve.csv")
    cfg = V3Config()
    chans = load_channels(curve, cfg, mode=args.channel_mode)

    gt_depth = None
    if args.input_dir:
        raw, names = load_input_images(Path(args.input_dir), cfg.n_channels)
        print("输入: " + ", ".join(names))
        pixel_um = cfg.obj_pixel_um * (cfg.roi / float(raw.shape[1]))
        if args.gt_depth:
            gp = Path(args.gt_depth)
            if not gp.is_absolute():
                gp = Path(args.input_dir) / gp
            g = np.asarray(Image.open(gp)).astype(np.float32)
            scale, off = (float(x) for x in args.gt_encoding.split(":"))
            gt_depth = g / scale + off
    else:
        print(f"[演示] 生成 {args.demo_size}² 仿真七通道栈…")
        gtex, gt_depth = build_demo(args.demo_size)
        raw = simulate(gtex, gt_depth, chans, cfg)
        pixel_um = cfg.obj_pixel_um * (cfg.roi / float(args.demo_size))
        d = out / "input_demo"
        d.mkdir(exist_ok=True)
        for i in range(cfg.n_channels):
            save_png_u16(d / f"CH{i + 1}.png", raw[i])

    print("通道表: " + ", ".join(f"{c.name}={c.lam_center:.0f}nm@{c.z_center:+.1f}µm" for c in chans))
    res = reconstruct(raw, chans, cfg, pixel_um=pixel_um)

    depth, conf, edof = res["depth"], res["conf"], res["edof"]
    metrics = evaluate(depth, gt_depth, conf, cfg) if gt_depth is not None else None

    save_png_u16(out / "edof.png", edof)
    save_tif_f32(out / "edof_f32.tif", edof)
    save_tif_f32(out / "depth_um.tif", depth)
    save_png_u16(out / "depth_um_u16.png", (depth + 114.5) / 256.0)
    Image.fromarray(colorize((depth - np.percentile(depth, 1)) /
                             max(np.percentile(depth, 99) - np.percentile(depth, 1), 1e-6))).save(out / "depth_colormap.png")
    save_png_u16(out / "confidence.png", conf)
    Image.fromarray(((conf > cfg.conf_low) * 255).astype(np.uint8)).save(out / "valid_mask.png")
    if args.save_color:
        Image.fromarray((res["color"] * 255).astype(np.uint8)).save(out / "color_rgb.png")
        save_png_u16(out / "color_f32_red.tif", res["color"][..., 0])
    nv, nf = write_ply_binary(out / "model_3d.ply", edof, depth, pixel_um, step=max(1, edof.shape[0] // 300))
    Image.fromarray((res["shade"] * 255).astype(np.uint8)).save(out / "shade_3d.png")

    mid = depth.shape[0] // 2
    with open(out / "profile_stats.csv", "w", newline="", encoding="utf-8-sig") as f:
        wcsv = csv.writer(f)
        wcsv.writerow(["pixel_x", "pos_x_um", "depth_um", "edof", "confidence"])
        for x in range(depth.shape[1]):
            wcsv.writerow([x, f"{x * pixel_um:.3f}", f"{depth[mid, x]:.3f}",
                           f"{edof[mid, x]:.4f}", f"{conf[mid, x]:.4f}"])

    title = f"7-channel DFD v2 | MAE={metrics['mae_um']:.2f}µm RMSE={metrics['rmse_um']:.2f}µm" if metrics else "7-channel DFD v2"
    montage(raw, edof, depth, conf, res["color"], res["shade"], chans, cfg, title).save(out / "summary_result.png")

    info = {
        "channel_mode": args.channel_mode,
        "channels": [dict(name=c.name, lam_nm=c.lam_center, z_um=c.z_center, mag_scale=c.mag_scale) for c in chans],
        "obj_pixel_um": cfg.obj_pixel_um if args.input_dir else cfg.obj_pixel_um * (cfg.roi / float(args.demo_size)),
        "elapsed_s": round(res["elapsed"], 2),
        "vertices": nv, "faces": nf,
        "metrics": metrics,
    }
    (out / "metrics.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"完成 {res['elapsed']:.2f}s -> {out}")
    if metrics:
        print("深度指标: " + " ".join(f"{k}={v:.3f}" for k, v in metrics.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
