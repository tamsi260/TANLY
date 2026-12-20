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

try:
    from scipy import ndimage as _ndi
except Exception:
    _ndi = None

# ---------------------------------------------------------------------------
# 0. 基础算子（全部 numpy 实现，不依赖 scipy）
# ---------------------------------------------------------------------------


def _fft_shape(n: int) -> int:
    return int(2 ** math.ceil(math.log2(max(n, 2))))


def gaussian_blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """频域/可分离高斯模糊（反射填充抑制环绕）。sigma<=0.05 时直接返回副本。"""
    img = np.asarray(img, dtype=np.float32)
    if sigma is None or sigma <= 0.05:
        return img.copy()
    if _ndi is not None:
        return _ndi.gaussian_filter(img, sigma=float(sigma), mode="reflect").astype(np.float32)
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
    """方形中值滤波（size 必须为奇数，优先使用 scipy.ndimage）。"""
    if size <= 1:
        return img.astype(np.float32)
    if _ndi is not None:
        return _ndi.median_filter(np.asarray(img, dtype=np.float32), size=size, mode="reflect").astype(np.float32)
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
    """以图像中心为光轴的径向缩放（优先三阶双三次插值），用于模拟/消除横向色差。"""
    img = np.asarray(img, dtype=np.float32)
    if abs(scale - 1.0) < 1e-6:
        return img.copy()
    h, w = img.shape
    cy, cx = (h - 1) * 0.5, (w - 1) * 0.5
    inv = 1.0 / scale
    if _ndi is not None:
        mat = np.array([[inv, 0.0], [0.0, inv]], dtype=np.float64)
        off = np.array([cy - inv * cy, cx - inv * cx], dtype=np.float64)
        out = _ndi.affine_transform(img, mat, offset=off, order=3, mode="nearest")
        return np.clip(out, 0.0, 1.0).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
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
    active_channels: tuple[int, ...] = (1, 2, 3, 5, 6, 7)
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
        return len(self.active_channels)


@dataclass
class ChannelSpec:
    idx: int
    lam_center: float
    z_center: float
    mag_scale: float
    ch_num: int = 0

    @property
    def name(self) -> str:
        return f"CH{self.ch_num}" if self.ch_num > 0 else f"CH{self.idx + 1}"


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
        for i, ch_num in enumerate(cfg.active_channels):
            lc = cfg.band_nm[ch_num - 1]
            zc = float(np.interp(lc, la, za))
            sc = 1.0 + cfg.lateral_ca_ratio * ((lc - lam_mid) / lam_span)
            chans.append(ChannelSpec(i, float(lc), zc, sc, ch_num=ch_num))
    return chans


def psf_sigma_px(
    defocus_um: float,
    cfg: V3Config,
    pixel_um: Optional[float] = None,
    lam_nm: float = 551.0,
) -> float:
    """波长相关衍射 + 几何离焦的高斯等效 σ（像素），按 cfg.sigma_cap_px 截断。"""
    p = pixel_um if pixel_um else cfg.obj_pixel_um
    s_diff = (0.21 * (lam_nm * 1e-3) / cfg.na) / p
    s_def = (0.32 * cfg.na * abs(defocus_um)) / p
    return float(min(math.hypot(s_diff, s_def), cfg.sigma_cap_px))


# ---------------------------------------------------------------------------
# 2. 读图 / 写图
# ---------------------------------------------------------------------------


def read_fits_array(path: Path) -> tuple[np.ndarray, dict]:
    """无依赖读取标准 FITS 2D 灰度图像（支持 BITPIX 8/16/32/-32/-64 与 BZERO/BSCALE）。"""
    raw = path.read_bytes()
    header: dict[str, str] = {}
    pos = 0
    while pos < len(raw):
        block = raw[pos:pos + 2880]
        pos += 2880
        end_found = False
        for i in range(0, 2880, 80):
            card = block[i:i + 80].decode("ascii", errors="ignore")
            key = card[:8].strip()
            if key == "END":
                end_found = True
                break
            if "=" in card[8:10]:
                header[key] = card[10:].split("/")[0].strip()
        if end_found:
            break
    bitpix = int(header.get("BITPIX", 16))
    w = int(header.get("NAXIS1", 0))
    h = int(header.get("NAXIS2", 0))
    bzero = float(header.get("BZERO", 0.0))
    bscale = float(header.get("BSCALE", 1.0))
    dt = np.dtype({8: ">u1", 16: ">i2", 32: ">i4", -32: ">f4", -64: ">f8"}[bitpix])
    arr = np.frombuffer(raw, dtype=dt, count=w * h, offset=pos).reshape(h, w)
    arr = arr.astype(np.float32) * np.float32(bscale) + np.float32(bzero)
    return arr, header


def read_fits_pixel_um(folder: Path, cfg: V3Config) -> Optional[float]:
    """从目录内首个 FITS 文件的 XPIXSZ 头部计算真实物方像元尺寸（µm/px）。"""
    for p in sorted(folder.iterdir(), key=_natkey):
        if p.is_file() and p.suffix.lower() in (".fit", ".fits"):
            try:
                _, hdr = read_fits_array(p)
                if "XPIXSZ" in hdr:
                    return float(hdr["XPIXSZ"]) / cfg.mag
            except Exception:
                continue
    return None


def read_gray_float(path: Path) -> np.ndarray:
    if path.suffix.lower() in (".fit", ".fits"):
        arr, hdr = read_fits_array(path)
        bitpix = int(hdr.get("BITPIX", 16))
        mx = float(arr.max()) if arr.size else 1.0
        if bitpix == 8 and mx <= 255.0:
            arr = arr / 255.0
        elif mx > 1.0:
            arr = arr / 65535.0
        return np.clip(arr, 0.0, 1.0).astype(np.float32)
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


_IMAGE_EXTS = {".png", ".tif", ".tiff", ".bmp", ".jpg", ".jpeg", ".fit", ".fits"}
_AUX_KEYWORDS = (
    "depth_gt", "depth_", "preview", "预览", "summary",
    "edof", "confidence", "valid_mask", "shade_3d", "color_rgb",
    "model_3d", "示例",
)
_WAVELENGTH_RANGES = (
    (450, 465, 1), (470, 488, 2), (492, 510, 3),
    (515, 536, 4), (540, 570, 5), (575, 600, 6), (610, 670, 7),
)


def _is_aux_image(name: str) -> bool:
    low = name.lower()
    return any(k in low for k in _AUX_KEYWORDS)


def _extract_ch_num(name: str) -> Optional[int]:
    m = re.search(r"(?:^|[^a-z0-9])ch[_\-\s]?(\d+)(?!\d)", name, re.I)
    if m:
        ch_id = int(m.group(1))
        if 1 <= ch_id <= 7:
            return ch_id
    for m_nm in re.finditer(r"(\d{3})\s*nm", name, re.I):
        wl = int(m_nm.group(1))
        for lo, hi, ch_id in _WAVELENGTH_RANGES:
            if lo <= wl <= hi:
                return ch_id
    m_num = re.match(r"^0?([1-7])(?:\D|$)", Path(name).stem)
    if m_num:
        return int(m_num.group(1))
    return None


def _list_candidate_images(folder: Path) -> list[Path]:
    if not folder.exists() or not folder.is_dir():
        return []
    return sorted(
        [
            p for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() in _IMAGE_EXTS and not _is_aux_image(p.name)
        ],
        key=_natkey,
    )


def detect_input_dir_and_channels(
    input_dir: Path,
    preferred: tuple[int, ...] = (1, 2, 3, 5, 6, 7),
) -> tuple[Path, tuple[int, ...]]:
    """自动识别实际分色图目录（支持外层父目录）以及实际可用的 4–7 通道编号（自动跳过黑帧/废帧）。"""
    target_dir = Path(input_dir)
    files = _list_candidate_images(target_dir)
    if len(files) < 4 and target_dir.is_dir():
        sub_candidates = [
            sub for sub in sorted(target_dir.iterdir(), key=_natkey)
            if sub.is_dir() and len(_list_candidate_images(sub)) >= 4
        ]
        if len(sub_candidates) == 1:
            target_dir = sub_candidates[0]
            files = _list_candidate_images(target_dir)

    if len(files) >= 5:
        p95s, dranges = [], []
        for p in files:
            try:
                im = read_gray_float(p)
                p95s.append(float(np.percentile(im, 95)))
                dranges.append(float(np.percentile(im, 99) - np.percentile(im, 1)))
            except Exception:
                p95s.append(0.0)
                dranges.append(0.0)
        med_p95 = float(np.median(p95s))
        good_files = [
            p for p, p95, dr in zip(files, p95s, dranges)
            if not (p95 < 0.15 * max(med_p95, 1e-4) or dr < 0.02)
        ]
        if len(good_files) >= 4:
            files = good_files

    by_ch: dict[int, Path] = {}
    for p in files:
        ch_id = _extract_ch_num(p.name)
        if ch_id is not None and ch_id not in by_ch:
            by_ch[ch_id] = p

    if preferred and all(ch in by_ch for ch in preferred):
        return target_dir, tuple(preferred)
    if len(by_ch) >= 4:
        avail = tuple(sorted(by_ch.keys()))
        if len(avail) <= 6:
            return target_dir, avail
        return target_dir, tuple(preferred) if len(preferred) <= len(avail) else avail[:7]
    if len(files) == 6:
        return target_dir, (1, 2, 3, 5, 6, 7)
    if len(files) >= 7:
        return target_dir, tuple(preferred) if preferred else (1, 2, 3, 4, 5, 6, 7)
    return target_dir, tuple(preferred)


def find_curve_csv(input_dir: Path, default_csv: Path) -> Path:
    """优先使用输入目录或标定父目录中的 zemax_axial_curve*.csv，否则回退默认曲线。"""
    target_dir = Path(input_dir)
    for d in (target_dir, target_dir.parent):
        if not d.exists() or not d.is_dir():
            continue
        csvs = sorted(d.glob("zemax_axial_curve*.csv"), key=_natkey)
        if csvs:
            if d == target_dir or (d / "meta.json").exists() or (d / "depth_gt.png").exists():
                return csvs[0]
    return default_csv


def load_input_images(input_dir: Path, n: int = 6,
                      active_channels: Optional[tuple[int, ...]] = None) -> tuple[np.ndarray, list[str]]:
    files = _list_candidate_images(Path(input_dir))
    by_ch: dict[int, Path] = {}
    for p in files:
        ch_id = _extract_ch_num(p.name)
        if ch_id is not None and ch_id not in by_ch:
            by_ch[ch_id] = p
    if active_channels and all(ch in by_ch for ch in active_channels):
        pool = [by_ch[ch] for ch in active_channels]
    else:
        need = len(active_channels) if active_channels else n
        ch_files = [p for p in files if _extract_ch_num(p.name) is not None]
        pool = ch_files if len(ch_files) >= need else files
        pool = sorted(pool, key=_natkey)[:need]
        if len(pool) < need:
            raise FileNotFoundError(
                f"{input_dir} 中仅找到 {len(pool)} 张分色图，当前模式需要 {need} 张"
                f"（支持 6 通道 CH1/2/3/5/6/7 或 7 通道 CH1–CH7）。"
            )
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


def preprocess(raw: np.ndarray, chans: list[ChannelSpec],
               correct_lateral_ca: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    返回 (physical, phys_eq, focus_in)：
      physical  已做三阶双三次横向色差配准（保留原始通道亮度）
      phys_eq   以各通道中位数做全局增益均衡（保留局部对比度与光谱比例，供 EDOF 与真彩使用）
      focus_in  在 phys_eq 上按整栈 p99.5 统一归一化（供多频段 DoG 焦点测度使用）
    """
    nc = raw.shape[0]
    ref = chans[len(chans) // 2].mag_scale
    physical = np.empty_like(raw, dtype=np.float32)
    for i, c in enumerate(chans):
        physical[i] = radial_scale_image(raw[i], ref / c.mag_scale) if correct_lateral_ca else raw[i].astype(np.float32)
    meds = np.array([max(float(np.median(physical[i])), 1e-4) for i in range(nc)], dtype=np.float32)
    target_med = float(np.median(meds))
    phys_eq = np.clip(physical * (target_med / meds)[:, None, None], 0.0, 1.0).astype(np.float32)
    hi = float(np.percentile(phys_eq, 99.5))
    focus_in = (phys_eq / max(hi, 1e-6)).astype(np.float32)
    return physical, phys_eq, focus_in


# ---------------------------------------------------------------------------
# 4. 焦点测度 + PSF 模板表
# ---------------------------------------------------------------------------


def _donoho_noise_std(img: np.ndarray) -> float:
    """用 2D Haar 小波 HH 细节子带的 MAD 估计高频传感器白噪声标准差。"""
    if img.shape[0] < 4 or img.shape[1] < 4:
        return 0.005
    hh = 0.25 * (img[:-1:2, :-1:2] - img[:-1:2, 1::2] - img[1::2, :-1:2] + img[1::2, 1::2])
    return float(np.median(np.abs(hh))) / 0.6745 * 2.0


def _dog_bands(chans: list[ChannelSpec]) -> list[tuple[float, float]]:
    max_gap = float(np.max(np.diff([c.z_center for c in chans]))) if len(chans) > 1 else 0.0
    return [(0.8, 1.8), (1.8, 3.6), (3.6, 6.8)] if max_gap > 40.0 else [(0.8, 1.8), (1.8, 3.6), (3.6, 6.0)]


def _dog_response(sigma: float, s1: float, s2: float, alpha: float = 1.5) -> float:
    """1/f^alpha 纹理谱下 DoG 带通滤波与高斯离焦 PSF 卷积后的解析能量响应。"""
    a = sigma * sigma + s1 * s1
    b = sigma * sigma + s2 * s2
    if abs(alpha - 2.0) < 1e-6:
        return math.log(((a + b) ** 2) / (4.0 * a * b))
    p = 0.5 * alpha - 1.0
    return (2.0 * a) ** p - 2.0 * ((a + b) ** p) + (2.0 * b) ** p


def _estimate_depth_multiband(
    raw: np.ndarray,
    phys_eq: np.ndarray,
    focus_in: np.ndarray,
    chans: list[ChannelSpec],
    cfg: V3Config,
    pixel_um: Optional[float] = None,
    tile: int = 160,
):
    """多频段衍射匹配 DoG + 分层保边聚合 + 稀疏背景门控。"""
    nc, h, w = focus_in.shape
    hi = float(np.percentile(phys_eq, 99.5))
    rmeds = np.array([max(float(np.median(raw[i])), 1e-4) for i in range(nc)], dtype=np.float32)
    req = raw * (float(np.median(rmeds)) / rmeds)[:, None, None] / max(hi, 1e-6)
    sig_n = float(np.percentile([_donoho_noise_std(req[i]) for i in range(nc)], 25))

    bands = _dog_bands(chans)
    uniq_s = sorted(set(s for b in bands for s in b if s > 0.05))
    blurs = {s: np.stack([gaussian_blur(focus_in[i], s) for i in range(nc)], 0) for s in uniq_s}

    z_span = max(chans[-1].z_center - chans[0].z_center, 1.0)
    z_step = min(cfg.z_step_um, max(0.2, z_span / 160.0))
    z_grid = np.arange(chans[0].z_center - z_step, chans[-1].z_center + z_step + 1e-6, z_step, dtype=np.float64)
    nz, nb = z_grid.size, len(bands)

    P_bands, W_bands, T_bands, snr_bands = [], [], [], []
    fs_edof = np.zeros((nc, h, w), dtype=np.float32)
    guide0 = np.clip(phys_eq.mean(axis=0), 0.0, 1.0)
    p_um = pixel_um if pixel_um else cfg.obj_pixel_um

    for b_idx, (s1, s2) in enumerate(bands):
        t1 = 1.0 / (4.0 * math.pi * s1 * s1)
        t2 = 1.0 / (4.0 * math.pi * s2 * s2)
        t12 = 1.0 / (2.0 * math.pi * (s1 * s1 + s2 * s2))
        n_an = float((sig_n ** 2) * max(t1 - 2.0 * t12 + t2, 1e-7))

        sm = min(2.4, max(1.4, 0.45 * s2))
        Eb = np.stack([gaussian_blur((blurs[s1][i] - blurs[s2][i]) ** 2, sm) for i in range(nc)], 0)
        Eb_g = np.stack([np.maximum(guided_filter(guide0, Eb[i], 3, 2e-3), 0.0) for i in range(nc)], 0)
        Eb = 0.5 * Eb + 0.5 * Eb_g

        min_ch_p15 = float(np.percentile(np.min(Eb, axis=0), 15.0))
        floor_b = max(2.6 * n_an, 1.25 * min_ch_p15, 1e-10)
        Eb_clean = np.maximum(Eb - floor_b, 0.0)
        eb_sum = Eb_clean.sum(axis=0)
        eb_max = Eb_clean.max(axis=0)
        snr_b = eb_max / (eb_max + 4.0 * floor_b)
        snr_bands.append(snr_b)

        if b_idx == 0:
            w_b = snr_b
        elif b_idx == 1:
            w_b = snr_b * (0.35 + 0.65 * (1.0 - 0.75 * snr_bands[0]))
        else:
            prev_snr = np.maximum(snr_bands[0], snr_bands[1])
            w_b = snr_b * (0.15 + 0.85 * (1.0 - 0.90 * prev_snr))

        P_bands.append(np.sqrt(np.maximum(Eb_clean / (eb_sum + 1e-12), 1e-12)).astype(np.float32))
        W_bands.append(w_b.astype(np.float32))

        p99 = float(np.percentile(eb_sum, 99.0)) + 1e-12
        wt_edof = 1.0 if b_idx == 0 else (0.55 if b_idx == 1 else 0.15)
        fs_edof += wt_edof * (Eb_clean / p99)

        Tb = np.empty((nz, nc), dtype=np.float64)
        for k, z in enumerate(z_grid):
            for i, c in enumerate(chans):
                sig = psf_sigma_px(z - c.z_center, cfg, p_um, lam_nm=c.lam_center)
                Tb[k, i] = _dog_response(sig, s1, s2, alpha=1.5)
        Tb /= Tb.sum(axis=1, keepdims=True) + 1e-12
        T_bands.append(np.sqrt(Tb).astype(np.float32))

    best = np.empty((h, w), dtype=np.int32)
    c1 = np.empty((h, w), dtype=np.float32)
    c2 = np.empty((h, w), dtype=np.float32)
    max_gap = float(np.max(np.diff([c.z_center for c in chans]))) if nc > 1 else 0.0
    excl_um = max(min(cfg.conf_exclude_um, 0.12 * z_span), 0.25 * max_gap)
    zsep = max(int(round(excl_um / z_step)), 1)

    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            y1, x1 = min(y0 + tile, h), min(x0 + tile, w)
            nr, mc = y1 - y0, x1 - x0
            cnt = nr * mc
            cc = np.zeros((nz, cnt), dtype=np.float32)
            wt = np.zeros((1, cnt), dtype=np.float32)
            for bi in range(nb):
                wb = W_bands[bi][y0:y1, x0:x1].reshape(1, cnt)
                pb = P_bands[bi][:, y0:y1, x0:x1].reshape(nc, cnt)
                cc += wb * (2.0 - 2.0 * (T_bands[bi] @ pb))
                wt += wb
            cc /= np.maximum(wt, 1e-6)
            cols = np.arange(cnt)
            b = np.argmin(cc, axis=0)
            cc_min = cc[b, cols]
            mask = np.ones((nz, cnt), dtype=bool)
            for d in range(-zsep, zsep + 1):
                mask[np.clip(b + d, 0, nz - 1), cols] = False
            cc2 = np.where(mask, cc, np.inf).min(axis=0)
            best[y0:y1, x0:x1] = b.reshape(nr, mc)
            c1[y0:y1, x0:x1] = cc_min.reshape(nr, mc)
            c2[y0:y1, x0:x1] = cc2.reshape(nr, mc)

    depth = z_grid[best].astype(np.float64)
    inner = (best > 0) & (best < nz - 1)
    if np.any(inner):
        bi = best[inner]
        yk, xk = np.nonzero(inner)
        cmm = np.zeros(bi.size, dtype=np.float64)
        c00 = np.zeros(bi.size, dtype=np.float64)
        cpp = np.zeros(bi.size, dtype=np.float64)
        for b_idx in range(nb):
            wb = W_bands[b_idx][yk, xk].astype(np.float64)
            bT = P_bands[b_idx][:, yk, xk].T.astype(np.float64)
            Tb = T_bands[b_idx]
            cmm += wb * (2.0 - 2.0 * (bT * Tb[bi - 1]).sum(axis=1))
            c00 += wb * (2.0 - 2.0 * (bT * Tb[bi]).sum(axis=1))
            cpp += wb * (2.0 - 2.0 * (bT * Tb[bi + 1]).sum(axis=1))
        den = cmm - 2.0 * c00 + cpp
        with np.errstate(divide="ignore", invalid="ignore"):
            delta = np.where(np.abs(den) > 1e-9, 0.5 * (cmm - cpp) / den, 0.0)
        depth[inner] = z_grid[bi] + np.clip(np.nan_to_num(delta, 0.0), -0.5, 0.5) * z_step

    snr_any = np.maximum(np.maximum(snr_bands[0], snr_bands[1]), 0.85 * snr_bands[-1])
    f_peak = fs_edof.max(axis=0)
    f_med = float(np.median(f_peak))
    f_p99 = float(np.percentile(f_peak, 99.0)) + 1e-9
    sparse_gate = (
        np.clip((f_peak - 2.5 * f_med) / max(4.0 * f_med, 0.03 * f_p99), 0.0, 1.0)
        if f_med < 0.06 * f_p99 else np.ones_like(f_peak)
    )
    margin = np.clip((c2 - c1) / (np.abs(c1) + 1e-4) / 0.35, 0.0, 1.0)
    fit_q = np.clip(1.0 - c1 / 0.45, 0.0, 1.0)
    tex_snr = np.clip((snr_any - 0.30) / 0.40, 0.0, 1.0)
    conf = (margin ** 0.5) * tex_snr * (0.2 + 0.8 * fit_q) * sparse_gate
    return depth.astype(np.float32), conf.astype(np.float32), c1, z_grid, fs_edof.astype(np.float32)


def _bandpass_scales(chans: list[ChannelSpec], cfg: V3Config) -> list[float]:
    max_gap = float(np.max(np.diff([c.z_center for c in chans]))) if len(chans) > 1 else 0.0
    if max_gap > 40.0:
        return [1.5, 3.0, 6.0, 10.0]
    return [1.5, 3.0, 6.0][: cfg.n_scales]


def focus_stack(measured: np.ndarray, cfg: V3Config,
                scales: Optional[list[float]] = None) -> np.ndarray:
    """
    多尺度带通能量：F = Σ_s smooth( (I - G_s I)² )
    对高斯模糊图像，E[F] ≈ Σ_s c_s/(σ_img² + s²)，与深度模板同构，因此模板匹配有物理依据。
    """
    n = measured.shape[0]
    out = np.empty_like(measured, dtype=np.float32)
    scales = scales or [1.5, 3.0, 6.0][: cfg.n_scales]
    for i in range(n):
        img = measured[i]
        acc = np.zeros_like(img, dtype=np.float32)
        for s in scales:
            band = img - gaussian_blur(img, s)
            acc += gaussian_blur(band * band, 2.0)
        out[i] = acc
    return out


def model_template(chans: list[ChannelSpec], cfg: V3Config, z_grid: np.ndarray,
                   pixel_um: Optional[float] = None,
                   scales: Optional[list[float]] = None) -> np.ndarray:
    """(n_z, n_ch) 归一化响应模板：R_i(z)=Σ_s 1/(σ_i(z)²+s²)。"""
    scales = scales or _bandpass_scales(chans, cfg)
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
    scales = _bandpass_scales(chans, cfg)
    T = np.sqrt(model_template(chans, cfg, z_grid, pixel_um, scales=scales))  # (nz,nc)

    nz = z_grid.size
    cost = np.empty((h, w), dtype=np.float32)
    best = np.empty((h, w), dtype=np.int32)
    c1 = np.empty((h, w), dtype=np.float32)
    c2 = np.empty((h, w), dtype=np.float32)

    max_gap = float(np.max(np.diff([c.z_center for c in chans]))) if len(chans) > 1 else 0.0
    excl_um = max(cfg.conf_exclude_um, 0.25 * max_gap)
    zsep = max(int(round(excl_um / cfg.z_step_um)), 1)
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


def harmonic_fill(depth: np.ndarray, valid: np.ndarray, iters: int = 120) -> np.ndarray:
    """
    Neumann 边界 Red-Black SOR 调和补全（Laplace 膜插值）：
    使用 edge 填充替代会造成上下/左右环绕串色的 np.roll，在 1/4 分辨率主力收敛后回到全分辨率细化。
    """
    h, w = depth.shape
    d = depth.astype(np.float32).copy()
    m = valid.astype(np.float32)
    if m.sum() < 16:
        d[~valid] = float(np.median(d[valid])) if valid.any() else 0.0
        return d

    k = 4
    h4, w4 = max(1, h // k), max(1, w // k)
    d4 = _box_filter(d * m, k)[::k, ::k][:h4, :w4]
    m4 = _box_filter(m, k)[::k, ::k][:h4, :w4]
    v4 = m4 > 1e-3
    d4 = np.where(v4, d4 / np.maximum(m4, 1e-6), float(np.median(d[valid])))

    omega = 1.65
    yy4, xx4 = np.indices((h4, w4))
    red = ((yy4 + xx4) & 1) == 0
    upd_r, upd_b = red & (~v4), (~red) & (~v4)
    for _ in range(iters):
        p = np.pad(d4, 1, mode="edge")
        avg = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        d4 = np.where(upd_r, d4 + omega * (avg - d4), d4)
        p = np.pad(d4, 1, mode="edge")
        avg = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        d4 = np.where(upd_b, d4 + omega * (avg - d4), d4)

    up = np.repeat(np.repeat(d4, k, axis=0), k, axis=1)
    if up.shape[0] < h or up.shape[1] < w:
        up = np.pad(up, ((0, max(0, h - up.shape[0])), (0, max(0, w - up.shape[1]))), mode="edge")
    d = np.where(valid, d, up[:h, :w]).astype(np.float32)
    for _ in range(18):
        p = np.pad(d, 1, mode="edge")
        avg = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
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
                 cfg: V3Config, z_span: Optional[float] = None) -> np.ndarray:
    valid = conf > cfg.conf_low
    d0 = median_filter(depth, 3)
    bg = harmonic_fill(d0, valid)
    d = np.where(valid, d0, bg)
    gf = guided_filter(guide, d, cfg.gf_radius, cfg.gf_eps)
    step_guard = min(cfg.step_guard_um, max(1.5, 0.06 * z_span)) if z_span else cfg.step_guard_um
    step = np.abs(d - gf) > step_guard
    out = np.where(step, d, gf)
    bg_smooth = gaussian_blur(out, 2.5)
    out = np.where(valid, out, 0.35 * out + 0.65 * bg_smooth)
    out = gaussian_blur(out, 0.6)
    lo, hi = float(np.percentile(out, 0.2)), float(np.percentile(out, 99.8))
    return np.clip(out, lo, hi).astype(np.float32)


# ---------------------------------------------------------------------------
# 7. EDOF 融合 + 多光谱真彩
# ---------------------------------------------------------------------------


def _upsample_2d(img: np.ndarray, th: int, tw: int) -> np.ndarray:
    if _ndi is not None:
        return _ndi.zoom(img, (th / img.shape[0], tw / img.shape[1]), order=1).astype(np.float32)
    up = np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)
    if up.shape[0] < th or up.shape[1] < tw:
        up = np.pad(up, ((0, max(0, th - up.shape[0])), (0, max(0, tw - up.shape[1]))), mode="edge")
    return up[:th, :tw].astype(np.float32)


def laplacian_pyramid_fuse(imgs: np.ndarray, weights: np.ndarray, levels: int = 5) -> np.ndarray:
    """多尺度拉普拉斯金字塔 EDOF 融合（消除接缝并最大化微纹理对比度）。"""
    nc = imgs.shape[0]
    g_imgs, g_wts = [imgs.astype(np.float32)], [weights.astype(np.float32)]
    for _ in range(levels - 1):
        ci, cw = g_imgs[-1], g_wts[-1]
        if min(ci.shape[1], ci.shape[2]) <= 16:
            break
        ni = np.stack([gaussian_blur(ci[c], 1.2)[::2, ::2] for c in range(nc)], 0)
        nw = np.stack([gaussian_blur(cw[c], 1.2)[::2, ::2] for c in range(nc)], 0)
        nw = np.clip(nw, 0.0, None) + 1e-6
        nw /= nw.sum(axis=0, keepdims=True)
        g_imgs.append(ni)
        g_wts.append(nw)
    fused = np.sum(g_imgs[-1] * g_wts[-1], axis=0)
    for lvl in range(len(g_imgs) - 2, -1, -1):
        th, tw = g_imgs[lvl].shape[1], g_imgs[lvl].shape[2]
        up_f = _upsample_2d(fused, th, tw)
        lap = np.zeros((th, tw), dtype=np.float32)
        for c in range(nc):
            up_c = _upsample_2d(g_imgs[lvl + 1][c], th, tw)
            lap += g_wts[lvl][c] * (g_imgs[lvl][c] - up_c)
        fused = up_f + lap
    return np.clip(fused, 0.0, 1.0).astype(np.float32)


def fuse_edof(measured: np.ndarray, physical: np.ndarray, fs: np.ndarray,
              guide_hint: Optional[np.ndarray], cfg: V3Config) -> np.ndarray:
    """
    EDOF 融合：基于多频段焦点能量构造引导滤波权重图，再通过 5 层拉普拉斯金字塔融合。
    """
    nc = fs.shape[0]
    f_max = fs.max(axis=0, keepdims=True) + 1e-9
    wn = np.stack([gaussian_blur(np.clip(fs[i] / f_max[0], 0.0, 1.0) ** 3, 1.5) for i in range(nc)], 0)
    wn = wn + 1e-6
    wn /= wn.sum(axis=0, keepdims=True)
    if guide_hint is not None:
        ref_w = np.stack([guided_filter(guide_hint, wn[i], 4, 1e-3) for i in range(nc)], 0)
        ref_w = np.clip(ref_w, 0.0, None) + 1e-6
        wn = ref_w / ref_w.sum(axis=0, keepdims=True)
    return laplacian_pyramid_fuse(measured, wn, levels=5)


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
    """多光谱窄带辐照度 → 非均匀梯形积分 CIE XYZ → 白平衡 sRGB。返回 (h,w,3) float32。"""
    nc, h, w = measured.shape
    lam = np.array([c.lam_center for c in chans], dtype=np.float64)
    dl = np.ones(nc, dtype=np.float64)
    if nc >= 2:
        dl[0] = 0.5 * (lam[1] - lam[0])
        dl[-1] = 0.5 * (lam[-1] - lam[-2])
        if nc >= 3:
            dl[1:-1] = 0.5 * (lam[2:] - lam[:-2])
    M = np.empty((3, nc), dtype=np.float64)
    for i, lc in enumerate(lam):
        M[:, i] = [np.interp(lc, _CIE[:, 0], _CIE[:, k]) * dl[i] for k in (1, 2, 3)]
    # 白平衡归一化：使等能白光 (ones) 映射为中性白 (X=Y=Z=1)，消除缺通道偏色
    white_xyz = np.maximum(M.sum(axis=1, keepdims=True), 1e-9)
    M /= white_xyz
    xyz = np.einsum("ij,jhw->ihw", M, measured.astype(np.float64))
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


def _warp_sim(img: np.ndarray, scale: float, dy: float = 0.0, dx: float = 0.0, order: int = 3) -> np.ndarray:
    """围绕图像中心做相似变换（scale + 平移 dy, dx）。"""
    img = np.asarray(img, dtype=np.float32)
    if abs(scale - 1.0) < 1e-6 and abs(dy) < 1e-4 and abs(dx) < 1e-4:
        return img.copy()
    h, w = img.shape
    cy, cx = (h - 1) * 0.5, (w - 1) * 0.5
    inv = 1.0 / max(scale, 1e-6)
    if _ndi is not None:
        mat = np.diag([inv, inv])
        off = np.array([cy - inv * (cy + dy), cx - inv * (cx + dx)], dtype=np.float64)
        return _ndi.affine_transform(img, mat, offset=off, order=order, mode="nearest").astype(np.float32)
    return radial_scale_image(img, scale)


def compute_unclipped_mask(raw: np.ndarray, sat_thr: float = 0.975, dilate_px: int = 8) -> np.ndarray:
    """检测过曝截顶与晕光边缘，返回平滑有效权重 unclip_w ∈ [0, 1]。"""
    nc, h, w = raw.shape
    unclip = np.ones((nc, h, w), dtype=np.float32)
    for i in range(nc):
        sat = raw[i] >= sat_thr
        if sat.any():
            if _ndi is not None and dilate_px > 0:
                sat = _ndi.binary_dilation(sat, iterations=dilate_px)
            w_i = (~sat).astype(np.float32)
            unclip[i] = np.clip(gaussian_blur(w_i, 2.5), 0.0, 1.0)
    return unclip


def register_real_stack(
    raw: np.ndarray,
    unclip_w: np.ndarray,
    chans: list[ChannelSpec],
) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """
    掩膜高通归一化互相关自动配准：
      - 自动选择（有效区拉普拉斯清晰度 × 非过曝占比）最高的通道作为空间锚点；
      - 对其余各通道在下采样图上用掩膜高通图像搜索 (scale, dy, dx)；
      - 最后用三阶双三次插值统一对齐到锚点坐标系。
    """
    nc, h, w = raw.shape
    scores = []
    for i in range(nc):
        valid_f = float(np.mean(unclip_w[i] > 0.8))
        # 先做轻微高斯平滑消除传感器散粒噪声，再用 Tenengrad 衡量真实结构清晰度
        sm = gaussian_blur(raw[i], 1.5)
        gy, gx = np.gradient(sm)
        sh = float(np.mean(np.hypot(gx, gy) * (unclip_w[i] > 0.8)))
        scores.append(sh * (0.3 + 0.7 * valid_f))
    anchor_idx = int(np.argmax(scores))
    ref = raw[anchor_idx]
    ds = 2 if max(h, w) <= 1100 else 4
    r_ds = ref[::ds, ::ds]
    r_hp = r_ds - gaussian_blur(r_ds, 20.0)
    hd, wd = r_hp.shape
    wy, wx = np.hanning(hd)[:, None].astype(np.float32), np.hanning(wd)[None, :].astype(np.float32)
    fr = np.fft.rfft2(r_hp * wy * wx)
    cyd, cxd = hd // 2, wd // 2
    ms = min(28, cyd - 4, cxd - 4)

    aligned_raw = np.empty_like(raw, dtype=np.float32)
    aligned_w = np.empty_like(unclip_w, dtype=np.float32)
    report: list[dict] = []

    for i, c in enumerate(chans):
        if i == anchor_idx:
            aligned_raw[i] = raw[i].copy()
            aligned_w[i] = unclip_w[i].copy()
            report.append(dict(ch=c.name, is_anchor=True, scale=1.0, dy=0.0, dx=0.0,
                               ncc=1.0, unclipped_pct=round(100.0 * float(np.mean(unclip_w[i] > 0.8)), 1)))
            continue
        m_ds = raw[i, ::ds, ::ds]
        v_ds = (unclip_w[i, ::ds, ::ds] > 0.7).astype(np.float32)
        m_hp = (m_ds - gaussian_blur(m_ds, 20.0)) * v_ds
        best = (-1e18, 1.0, 0.0, 0.0)
        for sc in np.linspace(0.96, 1.04, 17):
            mw = _warp_sim(m_hp, float(sc), 0.0, 0.0, order=1)
            norm = float(np.sqrt(np.sum(mw * mw)) + 1e-6)
            cc = np.fft.fftshift(np.fft.irfft2(fr * np.conj(np.fft.rfft2(mw * wy * wx))))
            win = cc[cyd - ms:cyd + ms + 1, cxd - ms:cxd + ms + 1]
            iy, ix = np.unravel_index(np.argmax(win), win.shape)
            val = float(win[iy, ix]) / norm
            if val > best[0]:
                best = (val, float(sc), float((iy - ms) * ds), float((ix - ms) * ds))
        _, bsc, bdy, bdx = best
        best2 = best
        for sc in np.linspace(bsc - 0.008, bsc + 0.008, 9):
            mw = _warp_sim(m_hp, float(sc), bdy / ds, bdx / ds, order=1)
            norm = float(np.sqrt(np.sum(mw * mw)) + 1e-6)
            cc = np.fft.fftshift(np.fft.irfft2(fr * np.conj(np.fft.rfft2(mw * wy * wx))))
            win = cc[cyd - 6:cyd + 7, cxd - 6:cxd + 7]
            iy, ix = np.unravel_index(np.argmax(win), win.shape)
            val = float(win[iy, ix]) / norm
            if val > best2[0]:
                best2 = (val, float(sc), bdy + float((iy - 6) * ds), bdx + float((ix - 6) * ds))
        _, f_sc, f_dy, f_dx = best2
        aligned_raw[i] = np.clip(_warp_sim(raw[i], f_sc, f_dy, f_dx, order=3), 0.0, 1.0)
        aligned_w[i] = np.clip(_warp_sim(unclip_w[i], f_sc, f_dy, f_dx, order=1), 0.0, 1.0)
        report.append(dict(ch=c.name, is_anchor=False, scale=round(f_sc, 4), dy=round(f_dy, 1), dx=round(f_dx, 1),
                           ncc=round(float(best2[0]), 1),
                           unclipped_pct=round(100.0 * float(np.mean(unclip_w[i] > 0.8)), 1)))
    return aligned_raw, aligned_w, report


def equalize_real_illumination(
    aligned_raw: np.ndarray,
    aligned_w: np.ndarray,
    anchor_idx: int,
) -> np.ndarray:
    """非过曝区大尺度平场匀光 + 稳健雾底对比度匹配（对齐到锚点通道）。"""
    nc, h, w = aligned_raw.shape
    sig_bg = max(24.0, 0.08 * min(h, w))
    eq = np.empty_like(aligned_raw, dtype=np.float32)

    ref = aligned_raw[anchor_idx]
    ref_v = aligned_w[anchor_idx] > 0.6
    ref_p5 = float(np.percentile(ref[ref_v], 3)) if ref_v.any() else 0.05
    ref_p95 = float(np.percentile(ref[ref_v], 97)) if ref_v.any() else 0.95
    ref_span = max(ref_p95 - ref_p5, 0.05)

    for i in range(nc):
        im = aligned_raw[i]
        wt = np.maximum(aligned_w[i], 0.0)
        num = gaussian_blur(im * wt, sig_bg)
        den = gaussian_blur(wt, sig_bg) + 1e-4
        bg = np.maximum(num / den, 0.05)
        bg_med = float(np.median(bg))
        flat = im * (bg_med / bg)
        v = aligned_w[i] > 0.6
        lo = float(np.percentile(flat[v], 3)) if v.any() else 0.05
        hi = float(np.percentile(flat[v], 97)) if v.any() else 0.95
        span = max(hi - lo, 0.05)
        # 温和拉伸对比度，与锚点通道亮度分布对齐（消除 CH1–CH3 发灰发雾）
        norm = (flat - lo) / span
        eq[i] = np.clip(ref_p5 + norm * ref_span, 0.0, 1.0).astype(np.float32)
    return eq


def reconstruct_real(
    raw: np.ndarray,
    chans: list[ChannelSpec],
    cfg: V3Config,
    pixel_um: Optional[float] = None,
) -> dict:
    """
    实拍增强重建流水线（针对真实 G3M662M FITS 分色图）：
      1. 过曝截顶与晕光边缘自动掩膜
      2. 掩膜高通归一化互相关自动配准（消除切灯位移 + 横向色差重影）
      3. 大尺度平场匀光 + 同轴雾底对比度匹配
      4. 过曝屏蔽多频段 DoG 深度反演（输出 substrate=0 µm 向上为正的相对高度 height_um）
      5. 过曝屏蔽 5 层拉普拉斯金字塔 EDOF 融合 + 温和保边微对比度增强
    """
    t0 = time.time()
    unclip_w = compute_unclipped_mask(raw, sat_thr=0.975, dilate_px=8)
    aligned_raw, aligned_w, reg_report = register_real_stack(raw, unclip_w, chans)
    anchor_idx = next((i for i, r in enumerate(reg_report) if r.get("is_anchor")), len(chans) - 1)
    phys_eq = equalize_real_illumination(aligned_raw, aligned_w, anchor_idx)

    hi = float(np.percentile(phys_eq, 99.5))
    focus_in = (phys_eq / max(hi, 1e-6)).astype(np.float32)
    guide = np.clip(np.sum(phys_eq * aligned_w, axis=0) / np.maximum(np.sum(aligned_w, axis=0), 1e-4), 0.0, 1.0)

    depth, conf, cost, z_grid, fs_clean = _estimate_depth_multiband(
        aligned_raw, phys_eq, focus_in, chans, cfg, pixel_um=pixel_um
    )
    # 过曝像素的焦点能量和融合权重全部压制为 0，杜绝白斑渗漏
    fs_masked = fs_clean * (aligned_w ** 1.5)
    f_max = fs_masked.max(axis=0, keepdims=True) + 1e-9
    wn = np.stack([gaussian_blur(np.clip(fs_masked[i] / f_max[0], 0.0, 1.0) ** 3, 1.5) for i in range(len(chans))], 0)
    wn = wn * aligned_w + 1e-6 * np.maximum(aligned_w, 0.02)
    wn /= np.maximum(wn.sum(axis=0, keepdims=True), 1e-8)
    ref_w = np.stack([guided_filter(guide, wn[i], 4, 1e-3) for i in range(len(chans))], 0)
    ref_w = np.clip(ref_w, 0.0, None) * np.maximum(aligned_w, 0.02) + 1e-6
    wn = ref_w / np.maximum(ref_w.sum(axis=0, keepdims=True), 1e-8)

    edof = laplacian_pyramid_fuse(phys_eq, wn, levels=5)
    # 温和保边微对比度增强（无振铃）+ 稳健动态范围拉伸，使实拍 EDOF 对比通透
    detail = edof - gaussian_blur(edof, 1.4)
    edof = np.clip(edof + 0.30 * detail, 0.0, 1.0)
    e_lo, e_hi = float(np.percentile(edof, 1.0)), float(np.percentile(edof, 99.0))
    if e_hi - e_lo > 1e-4:
        edof = np.clip(0.02 + 0.96 * (edof - e_lo) / (e_hi - e_lo), 0.0, 1.0)
    edof = edof.astype(np.float32)

    z_span = max(chans[-1].z_center - chans[0].z_center, 1.0) if len(chans) > 1 else 1.0
    depth = refine_depth(depth, conf, edof, cfg, z_span=z_span)
    # 以底面基板（CH7 所在低位）为 0 µm，向上凸起结构为正高度
    z_base = float(np.percentile(depth, 5.0))
    height_um = np.clip(depth - z_base, 0.0, max(float(np.percentile(depth - z_base, 99.5)), 1.0)).astype(np.float32)

    valid = (conf > cfg.conf_low).astype(np.uint8)
    color_img = multispectral_color(phys_eq, chans)
    shade = hillshade(height_um, edof, pixel_um or cfg.obj_pixel_um)
    return dict(
        physical=aligned_raw, measured=phys_eq, focus=fs_masked, edof=edof,
        depth=height_um, raw_depth_z=depth, conf=conf, valid=valid, cost=cost,
        z_grid=z_grid, color=color_img, shade=shade, elapsed=time.time() - t0,
        reg_report=reg_report, unclip_w=aligned_w,
    )


def save_align_check(path: Path, raw: np.ndarray, aligned_eq: np.ndarray, reg_report: list[dict]) -> None:
    """导出配准检查对比图：左=锚点通道 vs CH3 配准前红青叠加，右=配准后红青叠加。"""
    anchor_idx = next((i for i, r in enumerate(reg_report) if r.get("is_anchor")), len(reg_report) - 1)
    cmp_idx = 0 if anchor_idx != 0 else min(1, len(reg_report) - 1)

    def _u8(a):
        lo, hi = float(np.percentile(a, 2)), float(np.percentile(a, 98))
        return np.clip((a - lo) / max(hi - lo, 1e-5), 0.0, 1.0)

    r_bef, c_bef = _u8(raw[anchor_idx]), _u8(raw[cmp_idx])
    rgb_bef = np.stack([r_bef, c_bef, c_bef], axis=-1)
    r_aft, c_aft = _u8(aligned_eq[anchor_idx]), _u8(aligned_eq[cmp_idx])
    rgb_aft = np.stack([r_aft, c_aft, c_aft], axis=-1)
    gap = np.full((rgb_bef.shape[0], 12, 3), 0.95, dtype=np.float32)
    out = np.concatenate([rgb_bef, gap, rgb_aft], axis=1)
    img = Image.fromarray((out * 255.0 + 0.5).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    fnt = _font(18)
    dr.text((12, 10), f"Before: {reg_report[anchor_idx]['ch']}(R) vs {reg_report[cmp_idx]['ch']}(C)", fill=(255, 230, 0), font=fnt)
    dr.text((rgb_bef.shape[1] + 24, 10), f"After Aligned (scale={reg_report[cmp_idx]['scale']}, dy={reg_report[cmp_idx]['dy']}, dx={reg_report[cmp_idx]['dx']})", fill=(0, 255, 160), font=fnt)
    img.save(path)


def reconstruct(raw: np.ndarray, chans: list[ChannelSpec], cfg: V3Config,
                pixel_um: Optional[float] = None,
                correct_lateral_ca: bool = True,
                real_mode: bool = False) -> dict:
    if real_mode:
        return reconstruct_real(raw, chans, cfg, pixel_um=pixel_um)
    t0 = time.time()
    physical, phys_eq, focus_in = preprocess(raw, chans, correct_lateral_ca=correct_lateral_ca)
    guide = np.clip(phys_eq.mean(axis=0), 0, 1)
    depth, conf, cost, z_grid, fs_clean = _estimate_depth_multiband(
        raw, phys_eq, focus_in, chans, cfg, pixel_um=pixel_um
    )
    edof = fuse_edof(phys_eq, physical, fs_clean, guide, cfg)
    z_span = max(chans[-1].z_center - chans[0].z_center, 1.0) if len(chans) > 1 else 1.0
    depth = refine_depth(depth, conf, edof, cfg, z_span=z_span)
    valid = (conf > cfg.conf_low).astype(np.uint8)
    color_img = multispectral_color(phys_eq, chans)
    shade = hillshade(depth, edof, pixel_um or cfg.obj_pixel_um)
    return dict(physical=physical, measured=phys_eq, focus=fs_clean, edof=edof,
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
    ap = argparse.ArgumentParser(description="多光谱超景深重建 v2（默认 6 通道屏蔽 CH4，支持 7 通道）")
    ap.add_argument("--input-dir", default="", help="含分色图的文件夹；留空则跑内置仿真")
    ap.add_argument("--output-dir", default="")
    ap.add_argument("--curve-csv", default="")
    ap.add_argument("--demo-size", type=int, default=512)
    ap.add_argument("--channels", default="1,2,3,5,6,7",
                    help="启用通道编号（1-based 逗号分隔），默认 1,2,3,5,6,7；7 通道用 1,2,3,4,5,6,7")
    ap.add_argument("--drop-ch", type=int, default=0,
                    help="便捷屏蔽单个通道编号（如 --drop-ch 4）；若同时指定则从 --channels 中剔除")
    ap.add_argument("--channel-mode", choices=["design", "bin"], default="design",
                    help="design=按设计波长取焦面（推荐）；bin=复现旧版等分 z 区间的行为")
    ap.add_argument("--no-ca-fix", action="store_true")
    ap.add_argument("--gt-depth", default="", help="深度真值图，用于计算 MAE/RMSE")
    ap.add_argument("--gt-encoding", default="256:-114.5",
                    help="uint16 真值解码 depth=v/scale+offset，形如 256:-114.5")
    ap.add_argument("--save-color", action="store_true", default=True)
    args = ap.parse_args()

    active_chs = tuple(int(x.strip()) for x in args.channels.split(",") if x.strip())
    if args.drop_ch:
        active_chs = tuple(c for c in active_chs if c != args.drop_ch)

    base = Path(__file__).resolve().parent
    out = Path(args.output_dir) if args.output_dir else (base / "output_v2")
    out.mkdir(parents=True, exist_ok=True)
    curve = Path(args.curve_csv) if args.curve_csv else (base / "zemax_axial_curve.csv")
    cfg = V3Config(active_channels=active_chs)
    chans = load_channels(curve, cfg, mode=args.channel_mode)

    gt_depth = None
    if args.input_dir:
        raw, names = load_input_images(Path(args.input_dir), cfg.n_channels, active_channels=cfg.active_channels)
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
        print(f"[演示] 生成 {args.demo_size}² 仿真 {cfg.n_channels} 通道栈 {cfg.active_channels}…")
        gtex, gt_depth = build_demo(args.demo_size)
        raw = simulate(gtex, gt_depth, chans, cfg)
        pixel_um = cfg.obj_pixel_um * (cfg.roi / float(args.demo_size))
        d = out / "input_demo"
        d.mkdir(exist_ok=True)
        for i, c in enumerate(chans):
            save_png_u16(d / f"{c.name}.png", raw[i])

    print("通道表: " + ", ".join(f"{c.name}={c.lam_center:.0f}nm@{c.z_center:+.1f}µm" for c in chans))
    res = reconstruct(raw, chans, cfg, pixel_um=pixel_um, correct_lateral_ca=not args.no_ca_fix)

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

    title = (f"{cfg.n_channels}-channel DFD v2 | MAE={metrics['mae_um']:.2f}µm RMSE={metrics['rmse_um']:.2f}µm"
             if metrics else f"{cfg.n_channels}-channel DFD v2 {cfg.active_channels}")
    montage(raw, edof, depth, conf, res["color"], res["shade"], chans, cfg, title).save(out / "summary_result.png")

    info = {
        "channel_mode": args.channel_mode,
        "active_channels": list(cfg.active_channels),
        "n_channels": cfg.n_channels,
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
