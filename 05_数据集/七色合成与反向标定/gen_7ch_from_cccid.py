#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_7ch_from_cccid.py —— 从 CCCID_V2 多焦面栈逆向合成“七色分时色差”七通道训练数据
=====================================================================================

数据前提
--------
CCCID_V2（Cervical Cancer Cell Image Database v2）每个视场有 11 张焦面序列：
文件名末尾 0~10 为焦面号，官方 README 注明 “acquired at 1 µm focus intervals”，
即 384×384 的焦栈，轴向量程 10 µm。

逆向思路（白光亮场焦栈 → 我们 V3 七通道模态）
-----------------------------------------------
1. 由 11 层焦栈算聚焦评价量（修正拉普拉斯 + Tenengrad），得 per-pixel 对焦层号 → 焦栈深度 d_focus；
2. 同时由 EDOF 的光学密度（1−亮度）估出细胞“厚度场” → 形貌深度 d_density（核最厚、胞质次之、背景最薄）；
   --depth-mode density|focus|hybrid（默认 hybrid = 0.7·density + 0.3·focus）决定二者混合比例；
3. 把深度线性映射到 7 个波段的焦移量程（默认 −114.5 ~ +56.0 µm，跨度 170.5 µm，
   即轴向放大 k = 17.05×，可用 --z-span-um 改；k 只是训练用的“轴向放大”，不代表真实物高，
   真实宫颈涂片细胞厚度仅 3~8 µm，远小于本系统 28 µm 的通道间距，必须放大才有分层可学）；
4. 对第 i 个波段 λ_i，按几何离焦高斯等效 PSF
       σ = hypot(0.21·λ̄/NA, 0.32·NA·|z − z_i|) / 像元
   对 EDOF 做分层模糊并按软分配权重合成该通道；
5. 叠加 3% 径向横向色差、7 波段光谱权重（用 RGB 作光谱代理：短波偏蓝、长波偏红）、
   视场渐晕与读出噪声；
6. 输出：每个视场一个文件夹，内含 CH1.png…CH7.png（16 bit）与 meta.json；
   EDOF、深度真值、七色合成图、深度伪彩图放在同层 aux/ 子目录。

依赖：仅 numpy + PIL（本机运行时无 scipy / matplotlib）。

用法
----
  python gen_7ch_from_cccid.py --limit 8 --demo     # 抽样 8 个视场 + 联系表
  python gen_7ch_from_cccid.py                      # 全量（约 322 视场，10~20 分钟）
  python gen_7ch_from_cccid.py --z-span-um 20       # 更“真实”的轴向跨度，分层不明显
  python gen_7ch_from_cccid.py --depth-mode focus   # 只用焦栈估深
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# 0. 常量与配置
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT.parent / "CCCID_V2_20807462"
ZEMAX_CSV = ROOT.parent.parent / "07_七色超景深重建程序" / "01_核心程序源码" / "zemax_axial_curve.csv"
OUT_DIR = ROOT / "output_7ch"

BAND_NM = (459.0, 478.0, 500.0, 524.0, 551.0, 584.0, 626.0)
N_CH = 7

CH_COLORS = (
    (59, 15, 112), (44, 127, 184), (65, 182, 196), (127, 205, 187),
    (199, 233, 180), (254, 196, 79), (215, 25, 28),
)

# sRGB 三原色的光谱代理（窄带滤光片近似高斯响应）
_SPECTRAL_PEAK = np.array([455.0, 545.0, 610.0])   # B, G, R
_SPECTRAL_SIGMA = np.array([35.0, 40.0, 45.0])

# 真值深度编码：uint16，1 LSB = 1/256 µm，零点在 −255.9 µm
DEPTH_ZERO_UM = 114.5


@dataclass
class Cfg:
    na: float = 0.44
    mag: float = 19.6
    size: int = 960
    fov_um: float = 142.0          # 384 px 原图对应的物方视场
    lateral_ca_ratio: float = 0.03
    z_span_um: float = 0.0         # >0 时强制深度跨度（µm，居中于通道中点）；0=用 7 通道 z 的 min~max
    z_lo: float = -114.5           # 深度映射下界（由 7 通道焦移量程决定）
    z_hi: float = 56.0             # 深度映射上界
    depth_smooth: float = 1.2      # 深度平滑（原图像素）
    focus_power: float = 6.0       # EDOF 融合的聚焦权重幂次
    density_sigma: float = 7.0     # 光学密度→厚度场的平滑半径（原图像素）
    density_blend: float = 0.7     # hybrid 模式下 density 的权重
    n_levels: int = 16             # 深度分层数（用于逐层模糊合成）
    noise: float = 0.006
    seed: int = 7

    @property
    def obj_pixel_um(self) -> float:
        return self.fov_um / self.size

    @property
    def k_axial(self) -> float:
        return (self.z_hi - self.z_lo) / 10.0

    @property
    def z_span(self) -> float:
        return self.z_hi - self.z_lo


# ---------------------------------------------------------------------------
# 1. 通道定义（与 07_七色超景深重建程序/reconstruct_7ch.py 同一套数学）
# ---------------------------------------------------------------------------

@dataclass
class ChannelSpec:
    idx: int
    lam_center: float
    z_center: float
    mag_scale: float


def load_channels(cfg: Cfg) -> list[ChannelSpec]:
    lam, z = [], []
    with open(ZEMAX_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lam.append(float(row["wavelength_um"]) * 1000.0)
            z.append(float(row["focus_shift_um"]))
    lam = np.asarray(lam)
    z = np.asarray(z)
    order = np.argsort(z)
    lam, z = lam[order], z[order]

    lam_mid = float(np.mean(BAND_NM))
    lam_span = float(max(BAND_NM) - min(BAND_NM))
    out = []
    for i, l in enumerate(BAND_NM):
        zi = float(np.interp(l, lam, z))
        scale = 1.0 + cfg.lateral_ca_ratio * ((l - lam_mid) / lam_span)
        out.append(ChannelSpec(i, l, zi, scale))
    return out


def psf_sigma_px(defocus_um: float, cfg: Cfg, sigma_cap: float = 24.0) -> float:
    """几何离焦 + 衍射底噪的等效高斯 sigma（像素）。封顶避免无意义的超大 FFT。"""
    px_um = cfg.obj_pixel_um
    sigma_diff = (0.21 * 0.55 / cfg.na) / px_um
    sigma_def = (0.32 * cfg.na * abs(defocus_um)) / px_um
    return float(min(math.hypot(sigma_diff, sigma_def), sigma_cap))


# ---------------------------------------------------------------------------
# 2. 纯 numpy 基础算子
# ---------------------------------------------------------------------------

def gaussian_blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """频域高斯模糊（reflect 边界）。"""
    if sigma < 0.35:
        return img.astype(np.float32)
    pad = int(3.0 * sigma) + 1
    padded = np.pad(img.astype(np.float32), pad, mode="reflect")
    fy = np.fft.fftfreq(padded.shape[0]).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(padded.shape[1]).astype(np.float32)[None, :]
    H = np.exp(-2.0 * (np.pi ** 2) * (sigma ** 2) * (fx ** 2 + fy ** 2))
    out = np.fft.irfft2(np.fft.rfft2(padded) * H, s=padded.shape)
    return out[pad:-pad, pad:-pad].astype(np.float32)


def bilinear_resize(img: np.ndarray, out_hw: tuple[int, int]) -> np.ndarray:
    h, w = img.shape[:2]
    oh, ow = out_hw
    if (h, w) == (oh, ow):
        return img.astype(np.float32)
    yy = (np.arange(oh, dtype=np.float32) + 0.5) * (h / oh) - 0.5
    xx = (np.arange(ow, dtype=np.float32) + 0.5) * (w / ow) - 0.5
    y0 = np.clip(np.floor(yy).astype(np.int32), 0, h - 1)
    x0 = np.clip(np.floor(xx).astype(np.int32), 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    wy = (yy - y0).astype(np.float32)[:, None]
    wx = (xx - x0).astype(np.float32)[None, :]
    if img.ndim == 3:
        wy, wx = wy[..., None], wx[..., None]
    a, b = img[y0][:, x0], img[y0][:, x1]
    c, d = img[y1][:, x0], img[y1][:, x1]
    return ((a * (1 - wx) + b * wx) * (1 - wy) + (c * (1 - wx) + d * wx) * wy).astype(np.float32)


def radial_scale(img: np.ndarray, scale: float, cache: dict | None = None) -> np.ndarray:
    """绕中心径向缩放（模拟横向色差），双线性采样；采样索引按 (h,w,scale) 缓存。"""
    if abs(scale - 1.0) < 1e-6:
        return img.astype(np.float32)
    h, w = img.shape[:2]
    key = (h, w, round(scale, 6))
    idx = None if cache is None else cache.get(key)
    if idx is None:
        cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        sy = np.clip(cy + (yy - cy) / scale, 0, h - 1)
        sx = np.clip(cx + (xx - cx) / scale, 0, w - 1)
        y0 = np.floor(sy).astype(np.int32)
        x0 = np.floor(sx).astype(np.int32)
        y1 = np.clip(y0 + 1, 0, h - 1)
        x1 = np.clip(x0 + 1, 0, w - 1)
        idx = (y0, x0, y1, x1, (sy - y0).astype(np.float32), (sx - x0).astype(np.float32))
        if cache is not None:
            cache[key] = idx
    y0, x0, y1, x1, wy, wx = idx
    out = (img[y0, x0] * (1 - wx) + img[y0, x1] * wx) * (1 - wy) + \
          (img[y1, x0] * (1 - wx) + img[y1, x1] * wx) * wy
    return out.astype(np.float32)


def focus_map(lum: np.ndarray, smooth_sigma: float = 3.0) -> np.ndarray:
    """修正拉普拉斯 + Tenengrad 组合清晰度评价（与 07 程序 compute_focus_map 同构）。"""
    f = lum.astype(np.float32)
    lap = np.zeros_like(f)
    lap[:, 1:-1] = np.abs(-f[:, :-2] + 2.0 * f[:, 1:-1] - f[:, 2:])
    lap[1:-1, :] += np.abs(-f[:-2, :] + 2.0 * f[1:-1, :] - f[2:, :])
    gx = np.zeros_like(f)
    gy = np.zeros_like(f)
    gx[:, 1:-1] = (f[:, 2:] - f[:, :-2]) * 0.5
    gy[1:-1, :] = (f[2:, :] - f[:-2, :]) * 0.5
    score = 0.65 * lap + 0.35 * np.hypot(gx, gy)
    return gaussian_blur(score, smooth_sigma)


# ---------------------------------------------------------------------------
# 3. 焦栈 → EDOF + 深度
# ---------------------------------------------------------------------------

def stack_edof_and_focus_depth(planes: np.ndarray, cfg: Cfg):
    """返回 (edof_rgb, d_focus[0..10 层号], conf)。"""
    p = planes.shape[0]
    h, w = planes.shape[1:3]
    lum = planes.mean(axis=3)
    focus = np.zeros((p, h, w), dtype=np.float32)
    for i in range(p):
        focus[i] = focus_map(lum[i])

    fmax = np.max(focus, axis=0) + 1e-6
    wgt = np.power(np.clip(focus / fmax[None], 0.0, 1.0), cfg.focus_power)
    wgt /= (np.sum(wgt, axis=0, keepdims=True) + 1e-8)

    idx = np.arange(p, dtype=np.float32)[:, None, None]
    depth = np.sum(wgt * idx, axis=0).astype(np.float32)
    med = float(np.median(fmax)) + 1e-8
    conf = np.clip((fmax - med) / (3.0 * med + 1e-8), 0.0, 1.0).astype(np.float32)
    depth = depth * conf + float(np.mean(depth)) * (1.0 - conf)

    edof = np.sum(planes * wgt[:, :, :, None], axis=0)
    edof = np.clip(edof, 0.0, 1.0).astype(np.float32)
    return edof, depth, conf


def shape_depth(edof: np.ndarray, d_focus: np.ndarray, cfg: Cfg, mode: str) -> np.ndarray:
    """
    生成物方深度场（µm）。d_focus 单位是焦平面号（0~p-1）。
    - density：光学密度（1−亮度）平滑后作为“厚度场”，背景最薄、核最厚；
    - focus  ：焦栈聚焦评价得到的层号（受标本薄、景深大影响，层次弱）；
    - hybrid ：两者按 cfg.density_blend 加权（默认 0.7 密度 + 0.3 焦栈）。
    """
    lum = np.clip(edof.mean(axis=2), 0.0, 1.0)
    dens = gaussian_blur(1.0 - lum, cfg.density_sigma)
    lo, hi = np.percentile(dens, 2.0), np.percentile(dens, 98.0)
    t_density = np.clip((dens - lo) / (hi - lo + 1e-6), 0.0, 1.0)

    p_max = max(d_focus.max(), 1.0)
    t_focus = np.clip(d_focus / p_max, 0.0, 1.0)

    if mode == "density":
        t = t_density
    elif mode == "focus":
        t = t_focus
    else:
        t = cfg.density_blend * t_density + (1.0 - cfg.density_blend) * t_focus

    t = gaussian_blur(t.astype(np.float32), cfg.depth_smooth)
    # t=0（背景/最薄）→ z_lo（最少离焦的短波通道），t=1（核顶/最厚）→ z_hi
    return (cfg.z_lo + t * cfg.z_span).astype(np.float32)


# ---------------------------------------------------------------------------
# 4. 七通道前向成像
# ---------------------------------------------------------------------------

def spectral_weights(lam_nm: float) -> np.ndarray:
    w = np.exp(-0.5 * ((lam_nm - _SPECTRAL_PEAK) / _SPECTRAL_SIGMA) ** 2)
    return (w / (w.sum() + 1e-12)).astype(np.float32)      # (B, G, R)


def render_channels(edof, depth_um, chans, cfg, scache=None):
    """按 7 个波段的轴向对焦位置渲染 7 张单色通道图。返回 (frames, meta)。"""
    rng = np.random.default_rng(cfg.seed)
    h, w = depth_um.shape[:2]
    lum = np.clip(edof @ np.array([0.0722, 0.7152, 0.2126], dtype=np.float32), 0.0, 1.0)

    # 深度分层（等间距），每层用其中心深度做一次模糊，按软分配权重合成
    zmin, zmax = cfg.z_lo, cfg.z_hi
    edges = np.linspace(zmin, zmax, cfg.n_levels + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    lvl = np.clip(np.digitize(depth_um, edges) - 1, 0, cfg.n_levels - 1)
    step = edges[1] - edges[0]

    cache: dict[int, np.ndarray] = {}

    sz_cap_um = (24.0 - (0.21 * 0.55 / cfg.na) / cfg.obj_pixel_um) / (0.32 * cfg.na / cfg.obj_pixel_um)

    def blur_at(dz_um: float) -> np.ndarray:
        # 量化到 1 µm；超过 sigma 封顶对应的离焦量一律并入同一 key（此时 PSF 已饱和）
        dz = min(abs(dz_um), sz_cap_um)
        key = int(round(dz))
        v = cache.get(key)
        if v is None:
            v = gaussian_blur(lum, psf_sigma_px(dz, cfg))
            cache[key] = v
        return v

    frames = np.zeros((len(chans), h, w), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lum_w = np.array([0.0722, 0.7152, 0.2126], dtype=np.float32)

    for c in chans:
        acc = np.zeros((h, w), dtype=np.float32)
        lo = lvl
        frac = np.clip((depth_um - centers[lo]) / step, -1.0, 1.0).astype(np.float32)
        hi = np.clip(lo + np.sign(frac).astype(np.int32), 0, cfg.n_levels - 1)
        w_hi = np.abs(frac)
        w_lo = 1.0 - w_hi

        for a, wa in ((lo, w_lo), (hi, w_hi)):
            for lv in np.unique(a):
                acc += (a == lv).astype(np.float32) * wa * blur_at(centers[lv] - c.z_center)

        # 单色通道：窄带滤光片下探测器只得到“灰度×光谱响应”，因此通道图是灰度
        # 光谱权重只改变整幅图的响应系数（颜色信息已进入 composite_7ch.png 的伪彩）
        wb, wg, wr = spectral_weights(c.lam_center)
        resp = float(wr * lum_w[2] + wg * lum_w[1] + wb * lum_w[0]) * 3.0
        img = acc * resp
        p_hi = float(np.percentile(img, 99.5)) + 1e-6     # 逐通道自动曝光
        img = img / p_hi
        img = radial_scale(img, c.mag_scale, scache)
        gain = 0.95 + 0.05 * (xx / w) + 0.02 * math.sin(c.idx * 0.9)
        img = img * gain + rng.normal(0.0, cfg.noise, (h, w)).astype(np.float32)
        frames[c.idx] = np.clip(img, 0.0, 1.0)

    meta = {
        "z_per_plane_um": cfg.k_axial,
        "channel_z_um": [float(c.z_center) for c in chans],
        "depth_range_um": [float(depth_um.min()), float(depth_um.max())],
        "n_levels": cfg.n_levels,
        "n_blur_ops": len(cache),
    }
    return frames, meta


# ---------------------------------------------------------------------------
# 5. 数据集读取
# ---------------------------------------------------------------------------

_NAME_RE = re.compile(r"^(?P<case>\d+)_\((?P<x>\d+),(?P<y>\d+),(?P<z>\d+)\)\.jpe?g$", re.I)


def collect_fields(zip_path: Path):
    with zipfile.ZipFile(zip_path) as zf:
        groups: dict[tuple, list] = {}
        for name in zf.namelist():
            m = _NAME_RE.match(name.rsplit("/", 1)[-1])
            if not m:
                continue
            parts = name.split("/")
            cls = parts[1] if len(parts) > 2 else "unknown"
            key = (cls, m.group("case"), int(m.group("x")), int(m.group("y")))
            groups.setdefault(key, []).append((int(m.group("z")), name))
    return [(k, [n for _, n in sorted(v)]) for k, v in sorted(groups.items())]


def read_stack(zf: zipfile.ZipFile, names: list[str]) -> np.ndarray:
    arrs = []
    for n in names:
        with Image.open(io.BytesIO(zf.read(n))) as im:
            arrs.append(np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0)
    return np.stack(arrs, axis=0)


# ---------------------------------------------------------------------------
# 6. 输出与可视化
# ---------------------------------------------------------------------------

def save_u16(path: Path, arr: np.ndarray) -> None:
    a = np.clip(np.asarray(arr, dtype=np.float32), 0.0, 1.0)
    Image.fromarray((a * 65535.0 + 0.5).astype(np.uint16)).save(path)


def colorize_depth(depth_um: np.ndarray, z_lo: float, z_hi: float) -> np.ndarray:
    """深度伪彩（近似 turbo 色表），按 [z_lo, z_hi] 归一化。"""
    t = np.clip((depth_um - z_lo) / (z_hi - z_lo + 1e-6), 0.0, 1.0)
    anchors = np.array([
        [0.19, 0.07, 0.23], [0.27, 0.51, 0.71], [0.22, 0.73, 0.60],
        [0.55, 0.85, 0.35], [0.90, 0.80, 0.20], [0.85, 0.35, 0.15], [0.60, 0.05, 0.10],
    ], dtype=np.float32)
    pos = np.linspace(0.0, 1.0, len(anchors))
    return np.stack([np.interp(t, pos, anchors[:, i]) for i in range(3)], axis=-1).astype(np.float32)


def seven_color_composite(frames: np.ndarray) -> np.ndarray:
    cols = np.array(CH_COLORS, dtype=np.float32) / 255.0
    comp = np.zeros(frames.shape[1:] + (3,), dtype=np.float32)
    for i in range(frames.shape[0]):
        comp += frames[i][..., None] * cols[i][None, None, :]
    return np.clip(comp / (comp.max() + 1e-6), 0.0, 1.0) ** 0.85


def load_thumb(path: Path, thumb: int) -> Image.Image:
    with Image.open(path) as im:
        if im.mode.startswith("I"):
            a = np.asarray(im, dtype=np.float32) / 65535.0
            out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), mode="L").convert("RGB")
        else:
            out = im.convert("RGB")
    return out.resize((thumb, thumb), Image.LANCZOS)


def contact_sheet(items: list[dict], out_path: Path, thumb: int = 220) -> None:
    """审查用联系表：每个视场一行 [七色合成 | 深度 | CH1 | CH4 | CH7]。"""
    if not items:
        return
    cols, pad = 5, 8
    W = cols * thumb + (cols + 1) * pad
    H = len(items) * (thumb + 20) + (len(items) + 1) * pad
    sheet = Image.new("RGB", (W, H), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    titles = ("7ch", "depth", "CH1 459", "CH4 524", "CH7 626")
    for r, it in enumerate(items):
        y = pad + r * (thumb + 20)
        for c, name in enumerate(("composite", "depth", "ch1", "ch4", "ch7")):
            x = pad + c * (thumb + pad)
            sheet.paste(load_thumb(it[name], thumb), (x, y))
            draw.text((x + 2, y + thumb + 4), f"{it['label']} | {titles[c]}", fill=(15, 15, 15))
    sheet.save(out_path, quality=90)


def sharpen(img: np.ndarray, sigma: float = 1.4, amount: float = 0.45) -> np.ndarray:
    base = np.stack([gaussian_blur(img[..., c], sigma) for c in range(img.shape[2])], axis=-1)
    return np.clip(img + amount * (img - base), 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------
# 7. 单视场处理
# ---------------------------------------------------------------------------

def process_field(zf, names, cfg: Cfg, chans, scache, depth_mode: str):
    raw = read_stack(zf, names)
    edof_s, d_focus, _ = stack_edof_and_focus_depth(raw, cfg)
    depth_s = shape_depth(edof_s, d_focus, cfg, depth_mode)

    edof = sharpen(bilinear_resize(edof_s, (cfg.size, cfg.size)))
    depth_um = bilinear_resize(depth_s, (cfg.size, cfg.size))
    frames, meta = render_channels(edof, depth_um, chans, cfg, scache)
    return frames, depth_um, edof, meta


# ---------------------------------------------------------------------------
# 8. 主流程
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CCCID_V2 焦栈 → 七色分时色差七通道训练数据")
    ap.add_argument("--zip", action="append", default=None, help="输入 zip，可多次指定")
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--limit", type=int, default=0, help="每个 zip 最多处理多少视场（0=全部）")
    ap.add_argument("--size", type=int, default=960)
    ap.add_argument("--z-span-um", type=float, default=0.0,
                    help="强制深度跨度（µm，居中于通道中点）；0=取 7 通道焦移的 min~max（默认 171.5 µm）")
    ap.add_argument("--depth-mode", choices=("density", "focus", "hybrid"), default="hybrid")
    ap.add_argument("--n-levels", type=int, default=16)
    ap.add_argument("--demo", action="store_true", help="生成联系表")
    ap.add_argument("--no-demo", action="store_true")
    args = ap.parse_args(argv)

    cfg = Cfg(size=args.size, n_levels=args.n_levels)
    chans = load_channels(cfg)
    z_lo = min(c.z_center for c in chans)
    z_hi = max(c.z_center for c in chans)
    if args.z_span_um > 0:
        mid = 0.5 * (z_lo + z_hi)
        z_lo, z_hi = mid - 0.5 * args.z_span_um, mid + 0.5 * args.z_span_um
    cfg.z_lo, cfg.z_hi = float(z_lo), float(z_hi)
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    scache: dict = {}

    zips = [Path(p) for p in args.zip] if args.zip else sorted(DATASET_DIR.glob("*.zip"))
    if not zips:
        print(f"[错误] 未找到 zip：{DATASET_DIR}", file=sys.stderr)
        return 2

    print(f"输出目录 : {out_root}")
    print(f"像元/视场: {cfg.obj_pixel_um:.4f} µm/px, {cfg.fov_um:.1f} µm FOV, {cfg.size}×{cfg.size}")
    print("通道     : " + ", ".join(
        f"CH{c.idx+1}={c.lam_center:.0f}nm@{c.z_center:+.1f}µm" for c in chans))
    print(f"轴向映射 : 10 µm 焦栈 → {cfg.z_lo:+.1f}~{cfg.z_hi:+.1f} µm（{cfg.z_span:.1f} µm，"
          f"k={cfg.k_axial:.2f}×），"
          f"深度模型={args.depth_mode}, 分层={cfg.n_levels}")

    manifest, demo_items = [], []
    t0 = time.time()

    for zp in zips:
        dataset = zp.stem.replace("CCCID_V2_", "")
        fields = collect_fields(zp)
        if args.limit:
            fields = fields[: args.limit]
        print(f"\n== {zp.name}: {len(fields)} 个视场 ==")
        with zipfile.ZipFile(zp) as zf:
            for i, ((cls, case, x, y), names) in enumerate(fields, 1):
                frames, depth_um, edof, meta = process_field(zf, names, cfg, chans, scache, args.depth_mode)
                fdir = out_root / dataset / cls / f"{case}_{x}_{y}"
                fdir.mkdir(parents=True, exist_ok=True)
                adir = fdir / "aux"
                adir.mkdir(parents=True, exist_ok=True)

                for k in range(frames.shape[0]):
                    save_u16(fdir / f"CH{k+1}.png", frames[k])
                save_u16(adir / "edof.png", edof.mean(axis=2))

                d16 = np.clip((depth_um + DEPTH_ZERO_UM) * 256.0, 0, 65535).astype(np.uint16)
                Image.fromarray(d16).save(adir / "depth_um.png")

                Image.fromarray((seven_color_composite(frames) * 255).astype(np.uint8)).save(
                    adir / "composite_7ch.png")
                Image.fromarray((colorize_depth(depth_um, cfg.z_lo, cfg.z_hi) * 255).astype(np.uint8)).save(
                    adir / "depth_colormap.png")

                (fdir / "meta.json").write_text(json.dumps({
                    "dataset": dataset, "class": cls, "case": int(case),
                    "x": int(x), "y": int(y), "n_planes": len(names),
                    "size": cfg.size, "obj_pixel_um": cfg.obj_pixel_um,
                    "fov_um": cfg.fov_um, "na": cfg.na, "mag": cfg.mag,
                    "bands_nm": [c.lam_center for c in chans],
                    "channel_z_um": meta["channel_z_um"],
                    "depth_mode": args.depth_mode,
                    "z_lo_um": cfg.z_lo, "z_hi_um": cfg.z_hi,
                    "axial_magnification_k": cfg.k_axial,
                    "depth_range_um": meta["depth_range_um"],
                    "lateral_ca_ratio": cfg.lateral_ca_ratio,
                    "depth_encoding": f"uint16: depth_um = v/256 - {DEPTH_ZERO_UM}",
                }, ensure_ascii=False, indent=2), encoding="utf-8")

                manifest.append({
                    "dataset": dataset, "class": cls, "case": case, "x": x, "y": y,
                    "dir": str(fdir.relative_to(out_root)).replace("\\", "/"),
                    "n_planes": len(names), "depth_mode": args.depth_mode,
                })
                if args.demo and len(demo_items) < 24:
                    demo_items.append({
                        "label": f"{dataset}/{case}_{x}_{y}",
                        "composite": fdir / "aux" / "composite_7ch.png",
                        "depth": fdir / "aux" / "depth_colormap.png",
                        "ch1": fdir / "CH1.png",
                        "ch4": fdir / "CH4.png",
                        "ch7": fdir / "CH7.png",
                    })
                if i % 10 == 0 or i == len(fields):
                    el = time.time() - t0
                    print(f"  [{i}/{len(fields)}] {el:6.1f}s  {el / max(i, 1):.2f}s/视场", flush=True)

    with open(out_root / "manifest.csv", "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(manifest[0].keys()))
        wr.writeheader()
        wr.writerows(manifest)

    if demo_items and not args.no_demo:
        contact_sheet(demo_items, out_root / "preview_contact_sheet.jpg")
        print(f"\n联系表: {out_root / 'preview_contact_sheet.jpg'}")

    print(f"\n完成：{len(manifest)} 个视场，用时 {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



