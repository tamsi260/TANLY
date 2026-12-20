# -*- coding: utf-8 -*-
"""
七色分时色差编码超景深显微镜（V3.0）—— 7 张分色图合成超景深图与 3D 模型程序

直接运行（演示模式，自动生成 7 张 V3.0 仿真分色图并重建出图）：
    python reconstruct_7ch.py

处理实拍 7 张分色图（支持 PNG / TIF / BMP，8-bit 或 12/16-bit，按文件名顺序对应 CH1~CH7）：
    python reconstruct_7ch.py --input-dir "你的7张图片文件夹" --output-dir "输出目录"
"""

from __future__ import annotations

import argparse
import csv
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image
from scipy import ndimage, signal

import matplotlib
if matplotlib.get_backend().lower() not in ("tkagg", "qt5agg", "qtagg"):
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm

# 设置中文字体，避免图注乱码
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


# ---------------------------------------------------------------------------
# 1. V3.0 光学与相机参数配置（G3M662M + 19.6x/0.44 色散物镜）
# ---------------------------------------------------------------------------

@dataclass
class V3Config:
    na: float = 0.44
    mag: float = 19.6
    pixel_um: float = 2.9          # G3M662M (IMX662) 像元 2.9 um
    roi: int = 960                 # 960x960 硬件 ROI -> 物方 142x142 um
    n_channels: int = 7
    lateral_ca_ratio: float = 0.03 # 450->650 nm 全视场径向横向色差约 3%

    @property
    def obj_pixel_um(self) -> float:
        return self.pixel_um / self.mag  # ~0.148 um/px


@dataclass
class ChannelSpec:
    idx: int
    lam_min: float
    lam_max: float
    lam_center: float
    z_min: float
    z_max: float
    z_center: float
    mag_scale: float  # 相对中心通道 CH4 的径向放大率比例

    @property
    def name(self) -> str:
        return f"CH{self.idx + 1}"


def load_channels(csv_path: Path, cfg: V3Config) -> list[ChannelSpec]:
    lam_list, z_list = [], []
    if csv_path.exists():
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            for row in csv.reader(f):
                if len(row) < 2:
                    continue
                try:
                    lam_list.append(float(row[0]) * 1000.0)
                    z_list.append(float(row[1]))
                except ValueError:
                    continue
    if len(lam_list) < 2:
        lam_list = [450.0, 459.0, 479.0, 500.0, 524.0, 551.0, 583.0, 624.0, 650.0]
        z_list = [-130.0, -114.5, -86.0, -57.5, -29.0, -1.0, 27.5, 56.0, 69.0]

    lam = np.asarray(lam_list, dtype=np.float64)
    z = np.asarray(z_list, dtype=np.float64)
    order = np.argsort(z)
    zs, ls = z[order], lam[order]

    z_edges = np.linspace(zs[0], zs[-1], cfg.n_channels + 1)
    l_edges = np.interp(z_edges, zs, ls)

    lam_mid = 0.5 * (ls[0] + ls[-1])
    lam_span = max(ls[-1] - ls[0], 1e-6)

    channels: list[ChannelSpec] = []
    for i in range(cfg.n_channels):
        l0, l1 = float(l_edges[i]), float(l_edges[i + 1])
        lc = 0.5 * (l0 + l1)
        z0, z1 = float(z_edges[i]), float(z_edges[i + 1])
        # 线性近似径向横向色差放大率（450 nm 到 650 nm 总计约 3%）
        scale = 1.0 + cfg.lateral_ca_ratio * ((lc - lam_mid) / lam_span)
        channels.append(ChannelSpec(
            idx=i, lam_min=l0, lam_max=l1, lam_center=lc,
            z_min=z0, z_max=z1, z_center=0.5 * (z0 + z1),
            mag_scale=scale,
        ))
    return channels


# ---------------------------------------------------------------------------
# 2. 图像读写与 V3.0 仿真数据生成（无实拍图时用于立即可跑的演示）
# ---------------------------------------------------------------------------

def read_gray_float(path: Path) -> np.ndarray:
    if path.suffix.lower() in (".fit", ".fits"):
        from reconstruct_7ch_v2 import read_gray_float as _read_fits_gray
        return _read_fits_gray(path)
    im = Image.open(path)
    arr = np.asarray(im)
    if arr.ndim == 3:
        arr = arr[..., :3].mean(axis=2)
    arr = arr.astype(np.float32)
    if arr.max() > 255.0:
        # 12-bit 或 16-bit 图像归一化
        denom = 4095.0 if arr.max() <= 4095.0 else 65535.0
        arr = arr / denom
    elif arr.max() > 1.0:
        arr = arr / 255.0
    return np.clip(arr, 0.0, 1.0)


def radial_scale_image(img: np.ndarray, scale: float) -> np.ndarray:
    """以图像中心为光轴做亚像素径向缩放，用于模拟或消除 3% 横向色差。"""
    if abs(scale - 1.0) < 1e-5:
        return img.astype(np.float32).copy()
    h, w = img.shape
    cy, cx = (h - 1) * 0.5, (w - 1) * 0.5
    inv = 1.0 / scale
    mat = np.array([[inv, 0.0], [0.0, inv]], dtype=np.float64)
    offset = np.array([cy - inv * cy, cx - inv * cx], dtype=np.float64)
    out = ndimage.affine_transform(
        img.astype(np.float32), mat, offset=offset, order=3, mode="nearest"
    )
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def build_demo_sample(size: int = 512, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """构建带台阶、微沟槽、圆台与斜面的仿真显微样品（纹理 + 真实深度 um）。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    xn, yn = xx / size, yy / size

    # 丰富的多尺度表面微纹理（模拟金属/芯片/微结构漫反射表面）
    tex = (
        0.50
        + 0.12 * np.sin(2 * np.pi * 24 * xn)
        + 0.11 * np.sin(2 * np.pi * 29 * yn)
        + 0.07 * np.sin(2 * np.pi * 41 * (xn + yn))
        + 0.06 * np.cos(2 * np.pi * 53 * (xn - 0.7 * yn))
    )
    # 细微颗粒纹理
    grain = ndimage.gaussian_filter(rng.normal(0, 0.18, (size, size)).astype(np.float32), 1.0)
    tex = np.clip(tex + grain, 0.08, 0.95).astype(np.float32)

    # 3D 形貌（单位 um，覆盖 -100 ~ +60 um，跨越全部 7 个通道）
    depth = np.full((size, size), -85.0, dtype=np.float32)
    # 左侧高台阶 (+45 um)
    depth[int(0.12 * size):int(0.45 * size), int(0.10 * size):int(0.42 * size)] = 45.0
    # 顶部中间微沟槽（在 +15 um 台面上刻 -35 um 槽）
    depth[int(0.12 * size):int(0.42 * size), int(0.52 * size):int(0.88 * size)] = 15.0
    depth[int(0.22 * size):int(0.32 * size), int(0.58 * size):int(0.82 * size)] = -35.0
    # 左下圆台 (-15 um)
    r2 = (xx - 0.28 * size) ** 2 + (yy - 0.74 * size) ** 2
    depth[r2 <= (0.15 * size) ** 2] = -15.0
    # 右下连续斜面（-65 um -> +55 um）
    x0, x1 = int(0.52 * size), int(0.90 * size)
    y0, y1 = int(0.54 * size), int(0.88 * size)
    ramp = np.linspace(-65.0, 55.0, x1 - x0, dtype=np.float32)
    depth[y0:y1, x0:x1] = ramp[None, :]

    # 在台阶边缘叠加轻微光学轮廓对比度
    edges = ndimage.sobel(depth)
    tex = np.clip(tex - 0.08 * (np.abs(edges) > 2.0), 0.05, 0.98).astype(np.float32)
    return tex, depth


def channel_psf_sigma_px(defocus_um: float, cfg: V3Config, scale_factor: float = 1.0) -> float:
    """
    物理几何离焦半径 + 衍射底噪（换算到当前图像像素单位）。
    在 NA=0.44 下，几何弥散斑直径约为 2 * NA * |Δz|，高斯等效 sigma ≈ 0.35 * NA * |Δz|。
    """
    # 基准像素（以 960 ROI 为参考，按实际图像尺寸缩放）
    eff_px_um = cfg.obj_pixel_um * scale_factor
    sigma_diffraction_px = (0.21 * 0.55 / cfg.na) / eff_px_um
    sigma_defocus_px = (0.32 * cfg.na * abs(defocus_um)) / eff_px_um
    return float(math.hypot(sigma_diffraction_px, sigma_defocus_px))


def simulate_7ch_frames(
    tex: np.ndarray,
    depth: np.ndarray,
    channels: list[ChannelSpec],
    cfg: V3Config,
    seed: int = 7,
) -> np.ndarray:
    """按 7 通道光谱积分 PSF + 3% 径向横向色差 + 读出噪声生成 7 帧图像栈。"""
    rng = np.random.default_rng(seed)
    h, w = tex.shape
    scale_factor = cfg.roi / float(h)

    # 将连续深度离散到细步长（4 um）以加速空间变化卷积
    depth_q = np.round(depth / 4.0) * 4.0
    unique_d = np.unique(depth_q)

    frames = np.zeros((len(channels), h, w), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    for c in channels:
        # 通道内取 3 个子波长焦点模拟宽带“自带焦扫”积分效果
        sub_zs = np.linspace(c.z_min + 4.0, c.z_max - 4.0, 3)
        acc = np.zeros((h, w), dtype=np.float32)
        for z_f in sub_zs:
            layer_img = np.zeros((h, w), dtype=np.float32)
            for d_val in unique_d:
                sig = channel_psf_sigma_px(float(d_val - z_f), cfg, scale_factor)
                sig = min(sig, 18.0)
                blurred = ndimage.gaussian_filter(tex, sigma=sig, mode="nearest")
                mask = (depth_q == d_val)
                layer_img[mask] = blurred[mask]
            acc += layer_img / len(sub_zs)

        # 施加该通道的径向横向色差放大率（约 3% 全程）
        img = radial_scale_image(acc, c.mag_scale)
        # 模拟轻微通道光照不均与传感器噪声
        gain = 0.94 + 0.06 * (xx / w) + 0.03 * math.sin(c.idx * 0.9)
        img = img * gain + rng.normal(0.0, 0.005, (h, w)).astype(np.float32)
        frames[c.idx] = np.clip(img, 0.0, 1.0)
    return frames


# ---------------------------------------------------------------------------
# 3. 物理预处理 + 积分 PSF 反卷积 + DFD 深度反演 + EDOF 融合
# ---------------------------------------------------------------------------

def preprocess_stack(
    raw_stack: np.ndarray,
    channels: list[ChannelSpec],
    correct_lateral_ca: bool = True,
) -> np.ndarray:
    """通道亮度归一化 + 消除径向横向色差（对齐到中心通道基准）。"""
    out = np.zeros_like(raw_stack, dtype=np.float32)
    # 亮度归一化：使各通道均值对齐，避免某通道过亮干扰清晰度评价
    means = np.array([max(float(np.mean(raw_stack[i])), 1e-4) for i in range(len(channels))])
    target_mean = float(np.median(means))

    for i, c in enumerate(channels):
        img = np.clip(raw_stack[i] * (target_mean / means[i]), 0.0, 1.0)
        if correct_lateral_ca:
            img = radial_scale_image(img, 1.0 / c.mag_scale)
        out[i] = img
    return out


def wiener_deconvolve_channel(img: np.ndarray, psf_sigma_px: float, nsr: float = 0.015) -> np.ndarray:
    """
    频域正则化 Wiener 反卷积（对应每个通道 28 um 段内的轻度积分模糊恢复）。
    使用平滑反射填充抑制振铃。
    """
    if psf_sigma_px < 0.35:
        return img.astype(np.float32)
    pad = 16
    padded = np.pad(img.astype(np.float32), pad, mode="reflect")
    ph, pw = padded.shape
    fy = np.fft.fftfreq(ph)[:, None]
    fx = np.fft.fftfreq(pw)[None, :]
    # 通道内平均光学传递函数 OTF（高斯近似）
    H = np.exp(-2.0 * (np.pi ** 2) * (psf_sigma_px ** 2) * (fx ** 2 + fy ** 2))
    W = np.conj(H) / (np.abs(H) ** 2 + nsr)
    deconv = np.real(np.fft.ifft2(np.fft.fft2(padded) * W))
    deconv = deconv[pad:-pad, pad:-pad]
    return np.clip(deconv, 0.0, 1.0).astype(np.float32)


def compute_focus_map(img: np.ndarray, smooth_sigma: float = 4.0) -> np.ndarray:
    """抗噪型改进拉普拉斯 + Tenengrad 清晰度评价。"""
    # 轻微预平滑压制传感器高频散粒噪声，防止平坦区误判
    img32 = ndimage.gaussian_filter(img.astype(np.float32), sigma=0.75, mode="nearest")
    lx = np.abs(ndimage.convolve1d(img32, np.array([-1.0, 2.0, -1.0], dtype=np.float32), axis=1, mode="nearest"))
    ly = np.abs(ndimage.convolve1d(img32, np.array([-1.0, 2.0, -1.0], dtype=np.float32), axis=0, mode="nearest"))
    sml = lx + ly
    gx = ndimage.sobel(img32, axis=1, mode="nearest")
    gy = ndimage.sobel(img32, axis=0, mode="nearest")
    grad = np.hypot(gx, gy)
    score = 0.60 * sml + 0.40 * grad
    return ndimage.gaussian_filter(score, sigma=smooth_sigma, mode="nearest").astype(np.float32)


def _confidence_fill_depth(depth: np.ndarray, conf_w: np.ndarray, sigma: float) -> np.ndarray:
    """归一化卷积：由高置信度纹理区向低纹理平坦区平滑传播深度。"""
    num = ndimage.gaussian_filter(depth * conf_w, sigma=sigma, mode="nearest")
    den = ndimage.gaussian_filter(conf_w, sigma=sigma, mode="nearest") + 1e-6
    return (num / den).astype(np.float32)


def reconstruct_edof_and_depth(
    aligned_stack: np.ndarray,
    channels: list[ChannelSpec],
    cfg: V3Config,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    核心重建流水线：
      1) 逐通道轻度正则化 Wiener 反卷积（恢复 28 um 段内细节）
      2) 逐像素清晰度栈计算
      3) 置信度加权软融合 -> 全清晰超景深图 (EDOF)
      4) 对数抛物线亚通道 DFD 插值（修复首尾边界）+ 保边中值滤波 -> 连续深度图 (um)
    """
    n_ch, h, w = aligned_stack.shape
    scale_factor = cfg.roi / float(h)
    # 通道内平均离焦约 7 um 对应的积分 PSF 半径
    in_band_sigma = channel_psf_sigma_px(7.0, cfg, scale_factor) * 0.65

    deconv_stack = np.zeros_like(aligned_stack, dtype=np.float32)
    focus_stack = np.zeros_like(aligned_stack, dtype=np.float32)

    for i in range(n_ch):
        deconv_stack[i] = wiener_deconvolve_channel(aligned_stack[i], in_band_sigma, nsr=0.025)
        focus_stack[i] = compute_focus_map(aligned_stack[i], smooth_sigma=4.0)

    # --- 1) 超景深图 (EDOF) 软融合 ---
    # 用高幂次软权重避免通道切换接缝，同时保持反卷积后的锐度
    f_norm = focus_stack / (np.max(focus_stack, axis=0, keepdims=True) + 1e-6)
    weights = np.power(np.clip(f_norm, 0.0, 1.0), 6.0)
    weights /= np.sum(weights, axis=0, keepdims=True) + 1e-8
    edof = np.sum(deconv_stack * weights, axis=0)
    edof = np.clip(edof, 0.0, 1.0).astype(np.float32)

    # --- 2) 连续深度图 (DFD 亚通道插值 + 置信度引导防毛刺平滑) ---
    z_centers = np.array([c.z_center for c in channels], dtype=np.float32)
    dz = float(np.mean(np.diff(z_centers))) if n_ch > 1 else 28.4

    best = np.argmax(focus_stack, axis=0)
    yy, xx = np.mgrid[0:h, 0:w]
    f_max = focus_stack[best, yy, xx]
    f_sum = np.sum(focus_stack, axis=0) + 1e-6
    confidence = np.clip(f_max / f_sum, 0.0, 1.0).astype(np.float32)

    # 仅对内部通道 (1..n_ch-2) 做对数高斯三点抛物线插值；首尾通道做单侧比值微调
    depth = z_centers[best].copy()
    inner = (best > 0) & (best < n_ch - 1)
    if np.any(inner):
        bi = best[inner]
        yi, xi = yy[inner], xx[inner]
        l0 = np.log(np.maximum(focus_stack[bi - 1, yi, xi], 1e-6))
        l1 = np.log(np.maximum(focus_stack[bi, yi, xi], 1e-6))
        l2 = np.log(np.maximum(focus_stack[bi + 1, yi, xi], 1e-6))
        denom = l0 - 2.0 * l1 + l2
        delta = np.where(np.abs(denom) > 1e-5, 0.5 * (l0 - l2) / denom, 0.0)
        delta = np.clip(delta, -0.5, 0.5)
        depth[inner] = z_centers[bi] + delta * dz

    # 首通道 (CH1) 与尾通道 (CH7) 单侧修正
    at_first = (best == 0)
    if np.any(at_first):
        ratio = focus_stack[1, at_first] / np.maximum(focus_stack[0, at_first], 1e-6)
        depth[at_first] = z_centers[0] + 0.35 * dz * np.clip(ratio, 0.0, 1.0)
    at_last = (best == n_ch - 1)
    if np.any(at_last):
        ratio = focus_stack[n_ch - 2, at_last] / np.maximum(focus_stack[n_ch - 1, at_last], 1e-6)
        depth[at_last] = z_centers[-1] - 0.35 * dz * np.clip(ratio, 0.0, 1.0)

    # 纹理置信度：强纹理区保留原始测量，无纹理平坦区由周围高置信度区域平滑填充，消除 3D 毛刺
    depth_med = ndimage.median_filter(depth, size=5, mode="nearest")
    f_ref = float(np.percentile(f_max, 85)) + 1e-6
    f_floor = 0.08 * f_ref
    tex_conf = np.clip((f_max - f_floor) / (0.65 * f_ref - f_floor + 1e-6), 0.0, 1.0)
    w_conf = (tex_conf * confidence) ** 2 + 1e-4

    fill_coarse = _confidence_fill_depth(depth_med, w_conf, sigma=14.0)
    fill_fine = _confidence_fill_depth(depth_med, w_conf, sigma=5.0)
    depth_filled = 0.35 * fill_coarse + 0.65 * fill_fine
    depth = tex_conf * depth_med + (1.0 - tex_conf) * depth_filled

    # 最终轻度保边去噪
    depth = ndimage.median_filter(depth, size=5, mode="nearest")
    depth = ndimage.gaussian_filter(depth, sigma=1.0, mode="nearest")
    depth = np.clip(depth, channels[0].z_min, channels[-1].z_max).astype(np.float32)

    return edof, depth, confidence


# ---------------------------------------------------------------------------
# 4. 3D 模型导出（.ply）+ 截面统计（.csv）+ 高清出图（.png / .tif）
# ---------------------------------------------------------------------------

def export_ply_mesh(
    path: Path,
    edof: np.ndarray,
    depth_um: np.ndarray,
    pixel_um: float,
    step: int = 2,
    z_jump_threshold_um: float = 35.0,
) -> tuple[int, int]:
    """
    导出保棱角带纹理 3D 三角网格 (.ply)，可直接用 MeshLab / CloudCompare / Blender 打开。
    - (x, y, z) 单位均为微米 (um)
    - 颜色直接贴入全清晰超景深图 (EDOF) 灰度纹理
    - 跨大台阶断崖处自动跳过斜拉长三角面，避免伪斜面
    """
    d_sub = depth_um[::step, ::step]
    e_sub = edof[::step, ::step]
    gh, gw = d_sub.shape
    dx = pixel_um * step

    yy, xx = np.mgrid[0:gh, 0:gw]
    xs = (xx * dx).astype(np.float32).ravel()
    ys = (yy * dx).astype(np.float32).ravel()
    zs = d_sub.astype(np.float32).ravel()
    gray = np.clip(e_sub.ravel() * 255.0, 0, 255).astype(np.uint8)

    # 构造规则网格三角形索引
    idx = np.arange(gh * gw, dtype=np.int32).reshape(gh, gw)
    v00 = idx[:-1, :-1].ravel()
    v01 = idx[:-1, 1:].ravel()
    v10 = idx[1:, :-1].ravel()
    v11 = idx[1:, 1:].ravel()

    z00, z01, z10, z11 = zs[v00], zs[v01], zs[v10], zs[v11]
    ok1 = (np.abs(z00 - z01) < z_jump_threshold_um) & (np.abs(z00 - z10) < z_jump_threshold_um) & (np.abs(z01 - z10) < z_jump_threshold_um)
    ok2 = (np.abs(z11 - z01) < z_jump_threshold_um) & (np.abs(z11 - z10) < z_jump_threshold_um) & (np.abs(z01 - z10) < z_jump_threshold_um)

    f1 = np.stack([v00[ok1], v10[ok1], v01[ok1]], axis=1)
    f2 = np.stack([v01[ok2], v10[ok2], v11[ok2]], axis=1)
    faces = np.concatenate([f1, f2], axis=0)

    n_verts = len(xs)
    n_faces = len(faces)

    with open(path, "w", encoding="ascii") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {n_verts}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        f.write(f"element face {n_faces}\n")
        f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")
        for i in range(n_verts):
            g = int(gray[i])
            f.write(f"{xs[i]:.3f} {ys[i]:.3f} {zs[i]:.3f} {g} {g} {g}\n")
        for tri in faces:
            f.write(f"3 {tri[0]} {tri[1]} {tri[2]}\n")

    return n_verts, n_faces


def save_outputs(
    out_dir: Path,
    raw_stack: np.ndarray,
    edof: np.ndarray,
    depth_um: np.ndarray,
    confidence: np.ndarray,
    channels: list[ChannelSpec],
    pixel_um: float,
    gt_tex: Optional[np.ndarray] = None,
    gt_depth: Optional[np.ndarray] = None,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    h, w = edof.shape

    # 1. 保存单独的超景深图（PNG + 16-bit TIFF）与深度图（伪彩 PNG + 32-bit 浮点 TIFF）
    Image.fromarray((np.clip(edof, 0, 1) * 255).astype(np.uint8)).save(out_dir / "edof.png")
    Image.fromarray((np.clip(edof, 0, 1) * 65535).astype(np.uint16)).save(out_dir / "edof_16bit.tif")
    Image.fromarray(depth_um.astype(np.float32)).save(out_dir / "depth_um.tif")

    dmin, dmax = float(np.percentile(depth_um, 1)), float(np.percentile(depth_um, 99))
    dnorm = np.clip((depth_um - dmin) / max(dmax - dmin, 1e-6), 0.0, 1.0)
    rgba = cm.turbo(dnorm)
    Image.fromarray((rgba[..., :3] * 255).astype(np.uint8)).save(out_dir / "depth_colormap.png")

    # 2. 导出标准 3D 网格模型 (.ply)
    step = max(1, h // 200)
    n_verts, n_faces = export_ply_mesh(out_dir / "model_3d.ply", edof, depth_um, pixel_um, step=step)

    # 3. 导出中心水平截面轮廓 CSV
    mid_row = h // 2
    with open(out_dir / "profile_stats.csv", "w", newline="", encoding="utf-8-sig") as f:
        wcsv = csv.writer(f)
        wcsv.writerow(["pixel_x", "pos_x_um", "depth_um", "edof_intensity", "confidence"])
        for x in range(w):
            wcsv.writerow([
                x, f"{x * pixel_um:.3f}", f"{depth_um[mid_row, x]:.3f}",
                f"{edof[mid_row, x]:.4f}", f"{confidence[mid_row, x]:.4f}",
            ])

    # 4. 渲染单独的高清 3D 表面图（model_3d_preview.png）
    s3 = max(1, h // 160)
    d3 = depth_um[::s3, ::s3]
    e3 = edof[::s3, ::s3]
    yy3, xx3 = np.mgrid[0:d3.shape[0], 0:d3.shape[1]]
    X3 = xx3 * (pixel_um * s3)
    Y3 = yy3 * (pixel_um * s3)
    # 颜色混合：用伪彩表达高度，乘以 EDOF 局部明暗增强立体纹理质感
    c_height = cm.turbo(np.clip((d3 - dmin) / max(dmax - dmin, 1e-6), 0, 1))
    shade = 0.45 + 0.55 * np.clip(e3, 0, 1)[..., None]
    facecolors = np.clip(c_height[..., :3] * shade, 0, 1)

    fig3 = plt.figure(figsize=(8.5, 6.8), dpi=180)
    ax3 = fig3.add_subplot(111, projection="3d")
    ax3.plot_surface(
        X3, Y3, d3, facecolors=facecolors,
        rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False
    )
    ax3.set_title("七色分时色差超景深 · 3D 表面形貌重建", fontsize=13, fontweight="bold", pad=12)
    ax3.set_xlabel("X (µm)", fontsize=10)
    ax3.set_ylabel("Y (µm)", fontsize=10)
    ax3.set_zlabel("深度 Z (µm)", fontsize=10)
    ax3.view_init(elev=32, azim=-52)
    mappable = cm.ScalarMappable(cmap=cm.turbo)
    mappable.set_array([dmin, dmax])
    cb = fig3.colorbar(mappable, ax=ax3, shrink=0.62, pad=0.08)
    cb.set_label("高度 Z (µm)", fontsize=10)
    fig3.tight_layout()
    fig3.savefig(out_dir / "model_3d_preview.png", dpi=180)
    plt.close(fig3)

    # 5. 生成一张汇总展示大图（summary_result.png）：上排 N 张分色输入 + 下排 EDOF / 深度图 / 3D 模型
    n_ch = max(len(channels), 1)
    fig = plt.figure(figsize=(16, 9.2), dpi=160)
    gs_top = fig.add_gridspec(1, n_ch, left=0.04, right=0.96, top=0.90, bottom=0.66, wspace=0.14)
    gs_bot = fig.add_gridspec(1, 3, left=0.04, right=0.96, top=0.60, bottom=0.06, wspace=0.18)

    for i, c in enumerate(channels):
        ax = fig.add_subplot(gs_top[0, i])
        ax.imshow(raw_stack[i], cmap="gray", vmin=0, vmax=1)
        ax.set_title(f"{c.name} ({c.lam_center:.0f} nm)\n{c.z_center:+.0f} µm", fontsize=8.5)
        ax.axis("off")

    ax_edof = fig.add_subplot(gs_bot[0, 0])
    ax_edof.imshow(edof, cmap="gray", vmin=0, vmax=1)
    title_edof = "合成超景深图（EDOF）"
    if gt_tex is not None:
        mse = float(np.mean((gt_tex - edof) ** 2))
        psnr_val = 10.0 * math.log10(1.0 / max(mse, 1e-12))
        title_edof += f"\nPSNR = {psnr_val:.2f} dB"
    ax_edof.set_title(title_edof, fontsize=11, fontweight="bold")
    ax_edof.axis("off")

    ax_dep = fig.add_subplot(gs_bot[0, 1])
    im_d = ax_dep.imshow(depth_um, cmap="turbo", vmin=dmin, vmax=dmax)
    title_dep = "连续相对高度图（µm）"
    if gt_depth is not None:
        mae = float(np.mean(np.abs(depth_um - gt_depth)))
        title_dep += f"\nMAE = {mae:.2f} µm"
    ax_dep.set_title(title_dep, fontsize=11, fontweight="bold")
    ax_dep.axis("off")
    cb2 = fig.colorbar(im_d, ax=ax_dep, fraction=0.046, pad=0.04)
    cb2.set_label("Z (µm)", fontsize=9)

    ax_3d = fig.add_subplot(gs_bot[0, 2], projection="3d")
    ax_3d.plot_surface(
        X3, Y3, d3, facecolors=facecolors,
        rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False
    )
    ax_3d.set_title(f"3D 重建模型（{n_verts} 顶点 / {n_faces} 三角面）", fontsize=11, fontweight="bold")
    ax_3d.set_xlabel("X (µm)", fontsize=8.5)
    ax_3d.set_ylabel("Y (µm)", fontsize=8.5)
    ax_3d.set_zlabel("Z (µm)", fontsize=8.5)
    ax_3d.view_init(elev=32, azim=-52)

    fig.suptitle(f"{n_ch} 通道分时色差编码超景深显微镜（V3.1）—— 超景深与 3D 合成结果", fontsize=14, fontweight="bold", y=0.98)
    fig.savefig(out_dir / "summary_result.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    print(f"[完成] 3D 网格顶点数: {n_verts}, 三角面数: {n_faces}")


# ---------------------------------------------------------------------------
# 5. 命令行主入口
# ---------------------------------------------------------------------------

def load_input_images(
    input_dir: Path,
    n_channels: int = 7,
    active_channels: Optional[tuple[int, ...]] = None,
) -> np.ndarray:
    from reconstruct_7ch_v2 import _extract_ch_num, _list_candidate_images

    files = _list_candidate_images(Path(input_dir))
    by_ch: dict[int, Path] = {}
    for p in files:
        ch_id = _extract_ch_num(p.name)
        if ch_id is not None and ch_id not in by_ch:
            by_ch[ch_id] = p

    if active_channels and all(ch in by_ch for ch in active_channels):
        pool = [by_ch[ch] for ch in active_channels]
    else:
        need = len(active_channels) if active_channels else n_channels
        ch_files = [p for p in files if _extract_ch_num(p.name) is not None]
        pool = (ch_files if len(ch_files) >= need else files)[:need]
        if len(pool) < need:
            raise FileNotFoundError(f"目录 {input_dir} 中仅找到 {len(pool)} 张分色图片，当前模式需要 {need} 张。")

    print(f"读取实拍 {len(pool)} 张分色图片：")
    imgs = []
    for i, p in enumerate(pool):
        print(f"  [{i + 1}] {p.name}")
        imgs.append(read_gray_float(p))
    # 检查尺寸一致
    h0, w0 = imgs[0].shape
    for i in range(1, len(imgs)):
        if imgs[i].shape != (h0, w0):
            raise ValueError(f"图片尺寸不一致: {pool[i].name} 为 {imgs[i].shape}，期望 {(h0, w0)}")
    return np.stack(imgs, axis=0)


def main() -> None:
    parser = argparse.ArgumentParser(description="七色分时分色图片合成超景深图与 3D 模型")
    parser.add_argument("--input-dir", type=str, default="", help="包含 7 张分色图片的文件夹（留空则运行内置 V3.0 仿真演示）")
    parser.add_argument("--output-dir", type=str, default="", help="输出文件夹（默认程序同级 output/）")
    parser.add_argument("--curve-csv", type=str, default="", help="Zemax 波长-焦移 CSV 路径")
    parser.add_argument("--demo-size", type=int, default=512, help="演示模式图像尺寸（默认 512）")
    parser.add_argument("--no-ca-fix", action="store_true", help="跳过 3%% 径向横向色差校正（若输入图已提前配准）")
    args = parser.parse_args()

    t0 = time.perf_counter()
    base = Path(__file__).resolve().parent
    out_dir = Path(args.output_dir) if args.output_dir else (base / "output")
    curve_path = Path(args.curve_csv) if args.curve_csv else (base / "zemax_axial_curve.csv")

    cfg = V3Config()
    channels = load_channels(curve_path, cfg)

    gt_tex, gt_depth = None, None
    if args.input_dir:
        raw_stack = load_input_images(Path(args.input_dir), cfg.n_channels)
        pixel_um = cfg.obj_pixel_um * (cfg.roi / float(raw_stack.shape[1]))
    else:
        print(f"[演示模式] 自动生成 V3.0 七通道仿真图像栈（{args.demo_size}×{args.demo_size}）...")
        gt_tex, gt_depth = build_demo_sample(size=args.demo_size, seed=42)
        raw_stack = simulate_7ch_frames(gt_tex, gt_depth, channels, cfg, seed=7)
        # 同时保存 7 张仿真分色图，方便你查看输入样貌或直接作为测试输入
        frames_dir = out_dir / "input_7ch_demo"
        frames_dir.mkdir(parents=True, exist_ok=True)
        for i, c in enumerate(channels):
            Image.fromarray((raw_stack[i] * 255).astype(np.uint8)).save(frames_dir / f"{c.name}_{c.lam_center:.0f}nm.png")
        pixel_um = cfg.obj_pixel_um * (cfg.roi / float(args.demo_size))

    print("1/3 物理预处理（亮度归一化 + 3% 径向横向色差配准）...")
    aligned = preprocess_stack(raw_stack, channels, correct_lateral_ca=(not args.no_ca_fix))

    print("2/3 正则化反卷积 + DFD 连续测深 + 超景深融合...")
    edof, depth_um, conf = reconstruct_edof_and_depth(aligned, channels, cfg)

    print("3/3 导出超景深图、深度图、3D 网格（.ply）与汇总大图...")
    save_outputs(out_dir, raw_stack, edof, depth_um, conf, channels, pixel_um, gt_tex, gt_depth)

    elapsed = time.perf_counter() - t0
    print(f"\n全部完成！总耗时: {elapsed:.2f} s")
    print(f"总览大图   : {out_dir / 'summary_result.png'}")
    print(f"超景深图   : {out_dir / 'edof.png'}")
    print(f"3D 预览图  : {out_dir / 'model_3d_preview.png'}")
    print(f"3D 模型文件: {out_dir / 'model_3d.ply'}")


if __name__ == "__main__":
    main()
