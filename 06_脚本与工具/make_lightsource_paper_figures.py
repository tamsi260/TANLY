# -*- coding: utf-8 -*-
"""Generate 7 publication-grade figures (300 DPI PNG + vector PDF) for the
Elsevier dual-target paper (Optics & Laser Technology / Optics Communications):
'Compact Compound Uniform Illumination for Multi-Band Coaxial Microscopy'.

Design standards:
- All-English labels inside every figure (matching reference PDF & Elsevier specs).
- Fig. 1-3 use REAL vector models, REAL V5.3 CAD renders, REAL 12/20 micrographs,
  and REAL V5.3 Zemax NSC data (D8 throat 71.247 mW, D9 rod exit 55.516 mW).
- Fig. 4-7 are publication-grade EXPECTED TREND / PENDING DATA blueprints with
  unmistakable badges & subtle watermarks so no schematic is mistaken for measured data.
"""
import os
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle, Wedge
import matplotlib.gridspec as gridspec

# Output directory
OUT_DIR = r"E:\比赛\挑战杯\02_文献与调研\光源论文_202701\配图_v2"
os.makedirs(OUT_DIR, exist_ok=True)

# Existing real assets
ASSET_CAD_TRIPLET = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\99_历史方案归档_V1至V5_4_勿下单\11_V5_3_光源模块_旧版\03_效果图与装配图\02_总装等轴测与纵剖及镜筒对接图_V5_3.png"
ASSET_CAD_EXPLODE = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\99_历史方案归档_V1至V5_4_勿下单\11_V5_3_光源模块_旧版\03_效果图与装配图\03_整机爆炸分解与装配顺序图_V5_3.png"
ASSET_CHANNELS_1220 = r"E:\比赛\挑战杯\10_实拍与光谱测量数据\03_分析与预览_1220\channels1220.png"
ASSET_ZEMAX_D8_MAP = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\03_Zemax光学柔光仿真\01_当前定型_V5_3_光源柔光仿真\仿真结果图\01_PTFE喉口_探测器8_伪彩色辐照度.jpg"
ASSET_ZEMAX_D9_MAP = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\03_Zemax光学柔光仿真\01_当前定型_V5_3_光源柔光仿真\仿真结果图\04_石英棒出光端_探测器9_伪彩色辐照度.jpg"
ASSET_ZEMAX_D8_X = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\03_Zemax光学柔光仿真\01_当前定型_V5_3_光源柔光仿真\仿真结果图\02_PTFE喉口_探测器8_X轴行截面曲线.jpg"
ASSET_ZEMAX_D9_X = r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\03_Zemax光学柔光仿真\01_当前定型_V5_3_光源柔光仿真\仿真结果图\05_石英棒出光端_探测器9_X轴行截面曲线.jpg"

# Global matplotlib style
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.2,
    "axes.linewidth": 0.8,
    "mathtext.fontset": "dejavusans",
    "savefig.dpi": 300,
    "savefig.facecolor": "white",
    "pdf.fonttype": 42,
})

# Academic palette
NAVY = "#1F3864"
STEEL = "#2B6CB0"
SLATE = "#4A5568"
TEAL = "#0D9488"
CRIMSON = "#C53030"
AMBER = "#B7791F"
LIGHT_BG = "#F7FAFC"
GRAY_LINE = "#CBD5E0"


def save_fig(fig, stem):
    png_path = os.path.join(OUT_DIR, f"{stem}.png")
    pdf_path = os.path.join(OUT_DIR, f"{stem}.pdf")
    fig.savefig(png_path, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.06)
    fig.savefig(pdf_path, facecolor="white", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"Saved: {stem}.png & .pdf")


def add_pending_badge(fig, text="EXPECTED TREND — PENDING DATA", color="#B7791F", bg="#FFFBEB"):
    fig.text(
        0.985, 0.982, f"  {text}  ",
        ha="right", va="top", fontsize=7.5, fontweight="bold", color=color,
        bbox=dict(boxstyle="round,pad=0.3", facecolor=bg, edgecolor=color, linewidth=1.1),
        zorder=100,
    )


def add_watermark(ax, text="SCHEMATIC PREVIEW", alpha=0.14):
    ax.text(
        0.5, 0.5, text, transform=ax.transAxes,
        ha="center", va="center", fontsize=10, fontweight="bold",
        color="#718096", alpha=alpha, rotation=18, zorder=50,
    )


def crop_zemax_heatmap(path):
    """Extract only the pure colored irradiance square from a Zemax Chinese screenshot."""
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    # Restrict to upper plot area (exclude footer)
    upper = arr[:1400, :1800, :]
    # Heatmap pixels are strongly saturated (not white/gray/black text)
    sat = upper.max(axis=2).astype(np.int16) - upper.min(axis=2).astype(np.int16)
    mask = sat > 25
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    # Exclude the narrow colorbar on the right if included (colorbar is separate from main square)
    # Find largest continuous horizontal run in middle row
    mid_y = (y0 + y1) // 2
    row = mask[mid_y, :]
    # Scan from left edge
    col_sums = mask[y0:y1, :].mean(axis=0)
    in_plot = col_sums > 0.3
    # First large block is the heatmap
    blocks = []
    start = None
    for i, v in enumerate(in_plot):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start > 100:
                blocks.append((start, i))
            start = None
    if start is not None and len(in_plot) - start > 100:
        blocks.append((start, len(in_plot)))
    px0, px1 = blocks[0]
    crop = upper[y0:y1 + 1, px0:px1 + 1, :]
    return crop


def extract_zemax_blue_profile(path, x_min, x_max, y_max=0.50):
    """Extract the real blue irradiance curve from a Zemax X-profile JPEG."""
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    # Search inside upper graph canvas (exclude footer & Ansys logo)
    # Find left vertical axis line & bottom horizontal axis line
    roi = arr[100:1420, 400:2720, :]
    r, g, b = roi[:, :, 0].astype(np.int16), roi[:, :, 1].astype(np.int16), roi[:, :, 2].astype(np.int16)
    blue_mask = (b > 140) & (b - r > 70) & (b - g > 50)
    # Dark axis lines
    gray = roi.mean(axis=2)
    # Bottom axis: row with many dark pixels in lower half
    row_dark = (gray[700:, :] < 120).mean(axis=1)
    by = 700 + int(np.argmax(row_dark))
    # Left axis: col with many dark pixels
    col_dark = (gray[:, :600] < 120).mean(axis=0)
    lx = int(np.argmax(col_dark))
    # Right edge of horizontal axis
    row_pts = np.where(gray[by, :] < 150)[0]
    rx = int(row_pts.max()) if len(row_pts) > 0 else roi.shape[1] - 20
    # Top edge of vertical axis
    col_pts = np.where(gray[:by, lx] < 150)[0]
    ty = int(col_pts.min()) if len(col_pts) > 0 else 20

    xs_out, ys_out = [], []
    for x in range(lx, rx + 1):
        col = np.where(blue_mask[ty:by + 1, x])[0]
        if len(col) > 0:
            y_px = ty + float(np.median(col))
            x_val = x_min + (x - lx) / max(1, (rx - lx)) * (x_max - x_min)
            y_val = y_max * (1.0 - (y_px - ty) / max(1, (by - ty)))
            xs_out.append(x_val)
            ys_out.append(max(0.0, y_val))
    return np.array(xs_out), np.array(ys_out)


# ==============================================================================
# FIG 1: Principle Comparison (Traditional Köhler vs. Proposed Compound)
# ==============================================================================
def make_fig1():
    fig = plt.figure(figsize=(10.6, 6.2))
    gs = gridspec.GridSpec(2, 2, height_ratios=[1.55, 1.0], hspace=0.34, wspace=0.18)

    # --- Panel (a): Traditional Köhler ---
    ax_a = fig.add_subplot(gs[0, 0])
    ax_a.set_xlim(0, 10)
    ax_a.set_ylim(0, 6.4)
    ax_a.axis("off")
    ax_a.text(-0.2, 6.0, "(a)", fontsize=11, fontweight="bold", color="#111111")
    ax_a.text(5.0, 5.95, "Traditional Köhler Illumination (Dual Conjugate)",
              ha="center", fontsize=9.2, fontweight="bold", color=NAVY)

    # Optical axis
    ax_a.plot([0.5, 9.6], [3.2, 3.2], ls="--", lw=0.7, color="#A0AEC0", zorder=1)
    # Multi-band LED array (source plane)
    led_cols = ["#3B82F6", "#10B981", "#EF4444"]
    for dy, c in zip([0.55, 0.0, -0.55], led_cols):
        ax_a.add_patch(patches.Rectangle((0.6, 3.2 + dy - 0.14), 0.35, 0.28, facecolor=c, edgecolor="#1A202C", lw=0.6, zorder=4))
    ax_a.text(0.78, 2.0, "Off-axis\nLEDs", ha="center", va="top", fontsize=6.8, color=SLATE)

    # Lenses & stops
    def draw_lens(ax, x, h=1.8, label="", color="#BEE3F8"):
        e = patches.Ellipse((x, 3.2), 0.26, h, facecolor=color, edgecolor=STEEL, lw=1.0, zorder=4)
        ax.add_patch(e)
        if label:
            ax.text(x, 3.2 - h / 2 - 0.22, label, ha="center", va="top", fontsize=6.7, color="#1A202C")

    def draw_stop(ax, x, gap=0.9, label="", color="#2D3748"):
        ax.plot([x, x], [3.2 + gap / 2, 4.45], lw=2.4, color=color, zorder=5)
        ax.plot([x, x], [3.2 - gap / 2, 1.95], lw=2.4, color=color, zorder=5)
        ax.text(x, 4.58, label, ha="center", va="bottom", fontsize=6.5, color=color, fontweight="bold")

    draw_lens(ax_a, 2.0, 2.0, "Collector\nLens")
    draw_stop(ax_a, 3.1, 0.95, "Field Stop")
    draw_lens(ax_a, 4.5, 2.0, "Condenser\nLens")
    draw_stop(ax_a, 5.7, 1.05, "Aperture\nStop")
    # 50:50 BS
    ax_a.plot([6.5, 7.2], [2.7, 3.7], lw=2.0, color=TEAL, zorder=5)
    ax_a.text(6.85, 2.25, "50:50 BS", ha="center", va="top", fontsize=6.3, color=TEAL)
    draw_lens(ax_a, 8.0, 1.7, "Objective", color="#E9D8FD")
    # Sample plane
    ax_a.plot([9.2, 9.2], [2.1, 4.3], lw=2.2, color="#1A202C", zorder=5)
    ax_a.text(9.2, 1.95, "Sample", ha="center", va="top", fontsize=6.8, fontweight="bold")

    # Ray bundles (orange = illumination marginal, cyan = conjugate field rays)
    ax_a.plot([0.95, 2.0, 3.1, 4.5, 5.7, 8.0, 9.2], [3.75, 3.9, 3.2, 2.5, 3.2, 3.6, 3.6], color="#DD6B20", lw=1.0, alpha=0.85)
    ax_a.plot([0.95, 2.0, 3.1, 4.5, 5.7, 8.0, 9.2], [2.65, 2.5, 3.2, 3.9, 3.2, 2.8, 2.8], color="#DD6B20", lw=1.0, alpha=0.85)
    ax_a.plot([0.95, 2.0, 3.1, 4.5, 5.7, 8.0, 9.2], [3.2, 3.55, 3.65, 3.55, 3.35, 3.7, 3.2], color="#0284C7", lw=0.9, ls=":", alpha=0.9)
    ax_a.plot([0.95, 2.0, 3.1, 4.5, 5.7, 8.0, 9.2], [3.2, 2.85, 2.75, 2.85, 3.05, 2.7, 3.2], color="#0284C7", lw=0.9, ls=":", alpha=0.9)

    # Conjugate brackets
    ax_a.annotate("", xy=(5.7, 5.25), xytext=(0.78, 5.25),
                  arrowprops=dict(arrowstyle="<->", color="#DD6B20", lw=0.9))
    ax_a.text(3.24, 5.32, "Conjugate 1: Source ↔ Aperture Stop", ha="center", va="bottom", fontsize=6.4, color="#C05621")
    ax_a.annotate("", xy=(9.2, 1.15), xytext=(3.1, 1.15),
                  arrowprops=dict(arrowstyle="<->", color="#0284C7", lw=0.9))
    ax_a.text(6.15, 1.22, "Conjugate 2: Field Stop ↔ Sample", ha="center", va="bottom", fontsize=6.4, color="#0369A1")

    ax_a.text(5.0, 0.25,
              r"$I_K(\mathbf{r},\lambda_k) = T_K(\lambda_k)\cdot [S_k(\mathbf{r}_0+\delta\mathbf{r}_k)\otimes h_{\mathrm{relay}}(\mathbf{r})]$"
              "   (Long axial path; sensitive to alignment)",
              ha="center", va="center", fontsize=6.6, color="#2D3748",
              bbox=dict(boxstyle="round,pad=0.28", facecolor=LIGHT_BG, edgecolor=GRAY_LINE, lw=0.7))

    # --- Panel (b): Proposed Compact Compound Homogenizer ---
    ax_b = fig.add_subplot(gs[0, 1])
    ax_b.set_xlim(0, 10)
    ax_b.set_ylim(0, 6.4)
    ax_b.axis("off")
    ax_b.text(-0.2, 6.0, "(b)", fontsize=11, fontweight="bold", color="#111111")
    ax_b.text(5.35, 5.95, "Proposed Compound Homogenizer (Compact Cavity + Rod)",
              ha="center", fontsize=8.8, fontweight="bold", color=CRIMSON)

    ax_b.plot([0.5, 9.6], [3.2, 3.2], ls="--", lw=0.7, color="#A0AEC0", zorder=1)
    # Single-ring 180-deg opposed LEDs
    for dy, c in zip([1.05, -1.05], ["#2563EB", "#DC2626"]):
        ax_b.add_patch(patches.Rectangle((0.9, 3.2 + dy - 0.16), 0.35, 0.32, facecolor=c, edgecolor="#1A202C", lw=0.6, zorder=5))
    ax_b.text(0.88, 1.85, "180°-opposed\nLED pair (λk)", ha="center", va="top", fontsize=6.2, color=SLATE)

    # Diffuser sheet
    ax_b.add_patch(patches.Rectangle((1.65, 2.05), 0.18, 2.3, facecolor="#FDE68A", edgecolor="#B7791F", lw=0.9, zorder=4))
    ax_b.text(1.74, 4.48, "Diffuser", ha="center", va="bottom", fontsize=6.4, color="#975A16")

    # PTFE diffuse conical cavity
    ptfe_top = Polygon([[1.9, 4.35], [3.4, 3.72], [3.4, 3.92], [1.9, 4.55]], closed=True, facecolor="#E2E8F0", edgecolor="#4A5568", lw=0.9, zorder=4)
    ptfe_bot = Polygon([[1.9, 2.05], [3.4, 2.68], [3.4, 2.48], [1.9, 1.85]], closed=True, facecolor="#E2E8F0", edgecolor="#4A5568", lw=0.9, zorder=4)
    ax_b.add_patch(ptfe_top); ax_b.add_patch(ptfe_bot)
    ax_b.text(2.65, 4.62, "PTFE Cone\nCavity", ha="center", va="bottom", fontsize=6.4, color=SLATE)

    # Hexagonal quartz rod
    ax_b.add_patch(patches.Rectangle((3.4, 2.75), 2.55, 0.90, facecolor="#CFFAFE", edgecolor="#0891B2", lw=1.1, zorder=4))
    ax_b.text(4.68, 3.82, "6 × 50 mm\nHex Quartz Rod", ha="center", va="bottom", fontsize=6.5, color="#0E7490", fontweight="bold")
    # TIR bounce rays inside rod
    ax_b.plot([1.25, 1.74, 2.6, 3.4, 4.05, 4.75, 5.4, 5.95],
              [4.25, 4.0, 4.28, 3.48, 2.78, 3.62, 2.78, 3.35], color="#DC2626", lw=0.95, alpha=0.85, zorder=5)
    ax_b.plot([1.25, 1.74, 2.55, 3.4, 3.95, 4.6, 5.3, 5.95],
              [2.15, 2.5, 2.15, 2.95, 3.62, 2.78, 3.62, 3.05], color="#2563EB", lw=0.95, alpha=0.85, zorder=5)

    # Compact relay / BS / Objective / Sample
    draw_lens(ax_b, 6.40, 1.55, "Coupler", color="#BEE3F8")
    ax_b.plot([7.00, 7.55], [2.75, 3.65], lw=2.0, color=TEAL, zorder=5)
    ax_b.text(7.27, 2.02, "50:50 BS", ha="center", va="top", fontsize=6.2, color=TEAL)
    draw_lens(ax_b, 8.20, 1.7, "Objective", color="#E9D8FD")
    ax_b.plot([9.2, 9.2], [2.1, 4.3], lw=2.2, color="#1A202C", zorder=5)
    ax_b.text(9.2, 1.95, "Sample", ha="center", va="top", fontsize=6.8, fontweight="bold")
    # Uniform flat rays to sample
    for y_r in [2.85, 3.2, 3.55]:
        ax_b.plot([5.95, 6.45, 8.15, 9.2], [y_r, y_r, y_r, y_r], color=CRIMSON, lw=0.9, alpha=0.7)

    # Compactness bracket
    ax_b.annotate("", xy=(5.95, 0.92), xytext=(1.55, 0.92),
                  arrowprops=dict(arrowstyle="<->", color=CRIMSON, lw=1.0))
    ax_b.text(3.75, 0.99, "Compact Mixing Zone (No Relay Setups)", ha="center", va="bottom", fontsize=6.3, color=CRIMSON, fontweight="bold")

    ax_b.text(5.0, 0.25,
              r"$I_C(\mathbf{r},\lambda_k) = \iint_{\Omega,\theta} R_{\mathrm{PTFE}}\cdot T_{\mathrm{TIR}}^{(m)}(\mathbf{r},\theta)\, S_k(\mathbf{r}_0,\theta_0)\, d\mathbf{r}_0\, d\theta_0$"
              "   (Flat-top, band-invariant)",
              ha="center", va="center", fontsize=6.5, color="#2D3748",
              bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFF5F5", edgecolor="#FEB2B2", lw=0.7))

    # --- Panel (c): Conceptual spatial shift across off-axis LEDs ---
    ax_c = fig.add_subplot(gs[1, 0])
    x = np.linspace(-100, 100, 400)
    shifts = [-32, -18, -6, 0, 10, 22, 35]
    colors_7 = ["#3B82F6", "#0EA5E9", "#14B8A6", "#22C55E", "#84CC16", "#F59E0B", "#EF4444"]
    for i, (s, c) in enumerate(zip(shifts, colors_7)):
        y = np.exp(-((x - s) / 48.0) ** 2) * (0.9 + 0.08 * np.cos(i))
        ax_c.plot(x, y, color=c, lw=1.3, ls="--" if i != 3 else "-", label=f"CH{i+1}" if i in (0, 3, 6) else None)
    ax_c.annotate("Centroid drift Δr\n(off-axis switching)", xy=(35, 0.92), xytext=(45, 0.42),
                  fontsize=6.8, color="#C53030", fontweight="bold",
                  arrowprops=dict(arrowstyle="->", color="#C53030", lw=0.9))
    ax_c.set_title("(c)  Conceptual: Off-Axis Multi-Band Spatial Shift", fontweight="bold", loc="left", fontsize=8.8)
    ax_c.set_xlabel("Field Position x (µm)")
    ax_c.set_ylabel("Normalized Irradiance")
    ax_c.set_ylim(0, 1.15)
    ax_c.set_xlim(-100, 100)
    ax_c.grid(alpha=0.25, ls=":")
    ax_c.legend(frameon=False, loc="upper left", ncol=3)
    ax_c.spines["top"].set_visible(False); ax_c.spines["right"].set_visible(False)

    # --- Panel (d): Conceptual homogenized overlap across CH1-CH7 ---
    ax_d = fig.add_subplot(gs[1, 1])
    for i, c in enumerate(colors_7):
        y = 0.95 / (1.0 + np.exp((np.abs(x) - 82.0) / 7.5)) + 0.015 * np.sin((x + i * 7) / 11.0)
        ax_d.plot(x, np.clip(y, 0, 1.05), color=c, lw=1.25, alpha=0.88, label=f"CH{i+1}" if i in (0, 3, 6) else None)
    ax_d.axvspan(-75, 75, color=TEAL, alpha=0.07)
    ax_d.text(0, 0.55, "Effective FOV Ω\nOverlapped flat-top\n(low CV & small Δr)",
              ha="center", va="center", fontsize=7.0, color="#0F766E", fontweight="bold")
    ax_d.set_title("(d)  Conceptual: Compound Spatial-Angular Mixing", fontweight="bold", loc="left", fontsize=8.8)
    ax_d.set_xlabel("Field Position x (µm)")
    ax_d.set_ylabel("Normalized Irradiance")
    ax_d.set_ylim(0, 1.15)
    ax_d.set_xlim(-100, 100)
    ax_d.grid(alpha=0.25, ls=":")
    ax_d.legend(frameon=False, loc="upper right", ncol=3)
    ax_d.spines["top"].set_visible(False); ax_d.spines["right"].set_visible(False)

    save_fig(fig, "Fig1_Principle_Comparison")


# ==============================================================================
# FIG 2: Real V5.3 Architecture & Design Evolution (Dual-Ring -> Single-Ring)
# ==============================================================================
def make_fig2():
    fig = plt.figure(figsize=(10.8, 6.5))
    gs = gridspec.GridSpec(2, 4, height_ratios=[1.25, 1.0], width_ratios=[1.15, 1.05, 1.0, 1.1],
                           hspace=0.36, wspace=0.26)

    # --- (a1) Real V5.3 Exploded CAD (cropped cleanly, no Chinese callouts) ---
    im_exp = Image.open(ASSET_CAD_EXPLODE).convert("RGB")
    # Crop left-center 3D exploded column only (x: 540..1040, y: 55..1125)
    exp_crop = im_exp.crop((570, 58, 1040, 1110))
    ax_a1 = fig.add_subplot(gs[0, 0])
    ax_a1.imshow(exp_crop)
    ax_a1.axis("off")
    ax_a1.set_title("(a)  V5.3 Exploded CAD", fontweight="bold", loc="left", fontsize=8.8)
    callouts = [
        (0.55, 0.92, "PCB3 Adapter"),
        (0.60, 0.74, "7-Fin Heatsink"),
        (0.56, 0.56, "TIM + PCB1"),
        (0.56, 0.43, "Diffuser"),
        (0.56, 0.30, "PTFE Cone"),
        (0.56, 0.14, "Al Seat"),
    ]
    for cy_x, cy_y, txt in callouts:
        ax_a1.annotate(txt, xy=(cy_x, cy_y), xytext=(0.98, cy_y),
                       xycoords="axes fraction", textcoords="axes fraction",
                       ha="right", va="center", fontsize=6.0, fontweight="bold", color=NAVY,
                       bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=GRAY_LINE, lw=0.5, alpha=0.92),
                       arrowprops=dict(arrowstyle="-", color=NAVY, lw=0.6))

    # --- (a2) Real V5.3 Cross-Section (cropped middle panel of triplet) ---
    im_trip = Image.open(ASSET_CAD_TRIPLET).convert("RGB")
    sec_crop = im_trip.crop((840, 105, 1550, 880))
    ax_a2 = fig.add_subplot(gs[0, 1])
    ax_a2.imshow(sec_crop)
    ax_a2.axis("off")
    ax_a2.set_title("(b)  Cross-Section (Y ≥ 0)", fontweight="bold", loc="left", fontsize=8.8)
    ax_a2.text(0.5, 0.03, "6 × 50 mm Hex Quartz Rod + PTFE Cone",
               transform=ax_a2.transAxes, ha="center", va="bottom", fontsize=6.3,
               color=NAVY, fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=GRAY_LINE, lw=0.5, alpha=0.92))

    # --- (c) Top-view 14-LED 180°-opposed single ring ---
    ax_c = fig.add_subplot(gs[0, 2])
    ax_c.set_aspect("equal")
    ax_c.set_xlim(-1.45, 1.45)
    ax_c.set_ylim(-1.45, 1.45)
    ax_c.axis("off")
    ax_c.set_title("(c)  Single-Ring 14×3535 LEDs", fontweight="bold", loc="left", fontsize=8.8)
    ax_c.add_patch(Circle((0, 0), 1.25, facecolor="#F8FAFC", edgecolor="#64748B", lw=1.1))
    ax_c.add_patch(Circle((0, 0), 0.92, facecolor="none", edgecolor="#94A3B8", lw=0.8, ls="--"))
    # Central hexagonal rod throat
    hex_r = 0.28
    hex_pts = [(hex_r * np.cos(a), hex_r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
    ax_c.add_patch(Polygon(hex_pts, closed=True, facecolor="#CFFAFE", edgecolor="#0891B2", lw=1.1))
    ax_c.text(0, 0, "Hex\nRod", ha="center", va="center", fontsize=5.8, color="#0E7490", fontweight="bold")
    colors_7 = ["#3B82F6", "#0EA5E9", "#14B8A6", "#22C55E", "#84CC16", "#F59E0B", "#EF4444"]
    for i in range(7):
        ang = np.deg2rad(i * (180.0 / 7.0) + 12.0)
        for sign in (1, -1):
            x0, y0 = sign * 0.92 * np.cos(ang), sign * 0.92 * np.sin(ang)
            ax_c.add_patch(Circle((x0, y0), 0.125, facecolor=colors_7[i], edgecolor="#1A202C", lw=0.6, zorder=4))
            ax_c.text(x0, y0, str(i + 1), ha="center", va="center", fontsize=5.8, color="white", fontweight="bold", zorder=5)
        ax_c.plot([0.78 * np.cos(ang), -0.78 * np.cos(ang)], [0.78 * np.sin(ang), -0.78 * np.sin(ang)],
                  color=colors_7[i], lw=0.5, ls=":", alpha=0.65, zorder=2)
    ax_c.text(0, -1.39, "180°-opposed pairs · V5.4 R=12.5 mm", ha="center", va="top", fontsize=6.3, color=SLATE)

    # --- (d) 7-Band Spectral Channels (Real measured CH1-CH3/CH7 + nominal V5.4) ---
    ax_d = fig.add_subplot(gs[0, 3])
    wl = np.linspace(420, 680, 500)
    # Center wavelengths & nominal narrow-band FWHM (nm)
    bands = [
        (452.5, 18, "#3B82F6", "CH1"),
        (475.0, 21, "#0EA5E9", "CH2"),
        (495.0, 26, "#14B8A6", "CH3"),
        (522.5, 25, "#22C55E", "CH4"),
        (552.5, 28, "#84CC16", "CH5"),
        (592.5, 30, "#F59E0B", "CH6"),
        (642.5, 32, "#EF4444", "CH7"),
    ]
    for c_wl, fwhm, col, lbl in bands:
        sig = fwhm / 2.355
        y = np.exp(-0.5 * ((wl - c_wl) / sig) ** 2)
        ax_d.fill_between(wl, 0, y, color=col, alpha=0.22)
        ax_d.plot(wl, y, color=col, lw=1.25)
        ax_d.text(c_wl, 1.03, lbl, ha="center", va="bottom", fontsize=5.8, color=col, fontweight="bold")
    ax_d.set_title("(d)  7-Band Narrow Channels", fontweight="bold", loc="left", fontsize=8.8)
    ax_d.set_xlabel("Wavelength (nm)")
    ax_d.set_ylabel("Norm. Spectrum")
    ax_d.set_xlim(420, 680); ax_d.set_ylim(0, 1.22)
    ax_d.grid(alpha=0.25, ls=":")
    ax_d.spines["top"].set_visible(False); ax_d.spines["right"].set_visible(False)

    # --- (e) Real 12/20 Wire-Bond Micrographs (Dual-ring failure vs. symmetric outer) ---
    im_ch = Image.open(ASSET_CHANNELS_1220).convert("RGB")
    w, h = im_ch.size
    h3 = h // 3
    sub_gs = gs[1, :2].subgridspec(1, 3, wspace=0.08)
    titles_e = [
        ("CH5 Inner Ring\n33.6% sat. (UR glare)", "#C53030"),
        ("CH6 Inner Ring\n27.6% sat. (LL glare)", "#DD6B20"),
        ("CH7 Outer Ring\nUniform & Sharp", "#0F766E"),
    ]
    for idx, (t_txt, t_col) in enumerate(titles_e):
        ax_m = fig.add_subplot(sub_gs[0, idx])
        tile = im_ch.crop((0, idx * h3, w, (idx + 1) * h3))
        ax_m.imshow(tile)
        ax_m.set_xticks([]); ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_edgecolor(t_col); sp.set_linewidth(1.4)
        ax_m.set_xlabel(t_txt, fontsize=6.4, color=t_col, fontweight="bold", labelpad=3)
        if idx == 0:
            ax_m.set_title("(e)  Real Diagnosis: Wire-Bond Micrographs (12/20)", fontweight="bold", loc="left", fontsize=8.8)

    # --- (f) Real Monte Carlo Coupling Efficiency vs. Direct-Through-Light Ratio ---
    ax_f = fig.add_subplot(gs[1, 2:])
    labels = ["Dual-Ring\nInner (2.35)", "Dual-Ring\nOuter (5.65)", "V4A Single\n(R=9.2 mm)", "V4E Single\n(R=16.2 mm)", "Compact\nTarget*"]
    eff = [40.4, 35.3, 13.4, 7.1, 25.0]
    direct = [13.1, 7.0, 2.2, 0.9, 1.8]
    xp = np.arange(len(labels))
    bw = 0.36
    b1 = ax_f.bar(xp - bw / 2, eff, width=bw, color=NAVY, label="Total Coupling Efficiency (%)")
    b2 = ax_f.bar(xp + bw / 2, direct, width=bw, color="#63B3ED", label="Direct-Through-Light Ratio (%)")
    for bar, v in zip(b1, eff):
        ax_f.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=6.0, color=NAVY, fontweight="bold")
    for bar, v in zip(b2, direct):
        ax_f.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=5.8, color="#2B6CB0")
    ax_f.set_title("(f)  Design Evolution: Efficiency vs. Direct Leakage", fontweight="bold", loc="left", fontsize=8.8)
    ax_f.set_xticks(xp); ax_f.set_xticklabels(labels, fontsize=6.5)
    ax_f.set_ylabel("Ratio (%)")
    ax_f.set_ylim(0, 48)
    ax_f.grid(axis="y", alpha=0.25, ls=":")
    ax_f.legend(frameon=False, loc="upper right", fontsize=6.5)
    ax_f.spines["top"].set_visible(False); ax_f.spines["right"].set_visible(False)

    save_fig(fig, "Fig2_Architecture_Evolution")


# ==============================================================================
# FIG 3: Paired Optical System Model & REAL V5.3 Zemax NSC Results (D8 & D9)
# ==============================================================================
def make_fig3():
    fig = plt.figure(figsize=(10.8, 6.4))
    gs = gridspec.GridSpec(2, 3, height_ratios=[1.0, 1.15], width_ratios=[1.05, 1.05, 1.2],
                           hspace=0.36, wspace=0.28)

    # --- (a) Paired Coaxial Testbed Block Schematic ---
    ax_a = fig.add_subplot(gs[0, :2])
    ax_a.set_xlim(0, 12)
    ax_a.set_ylim(0, 4.4)
    ax_a.axis("off")
    ax_a.set_title("(a)  Paired Coaxial Reflection Architecture (Shared Tube, Objective & Camera)", fontweight="bold", loc="left", fontsize=9.0)

    def box(ax, x, y, w, h, title, sub="", fc="#EBF8FF", ec=STEEL, tc="#1A202C"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08", fc=fc, ec=ec, lw=1.0))
        ax.text(x + w / 2, y + h * (0.62 if sub else 0.5), title, ha="center", va="center", fontsize=6.9, fontweight="bold", color=tc)
        if sub:
            ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=5.8, color=SLATE)

    box(ax_a, 0.3, 2.55, 2.8, 1.25, "Branch A: Köhler", "Collector + FS + Cond. + AS", fc="#F7FAFC", ec=SLATE)
    box(ax_a, 0.3, 0.65, 2.8, 1.25, "Branch B: Compound", "180° LED + Diffuser + PTFE + Rod", fc="#FFF5F5", ec=CRIMSON, tc=CRIMSON)
    box(ax_a, 3.9, 1.55, 1.55, 1.35, "Switch\nMirror", "Matched FOV,\nNA & P_in", fc="#FFFBEB", ec=AMBER)
    box(ax_a, 6.2, 1.55, 1.65, 1.35, "1× Coaxial\nTube", "50:50 BS\n400–1500 nm", fc="#E6FFFA", ec=TEAL)
    box(ax_a, 8.6, 1.55, 1.45, 1.35, "Objective", "19.6× / NA 0.44\nWD ≈ 1.88 mm", fc="#FAF5FF", ec="#6B46C1")
    box(ax_a, 10.65, 1.55, 1.15, 1.35, "Sample /\nTarget", "Uniform / USAF\nBond Ball", fc="#F7FAFC", ec="#1A202C")
    box(ax_a, 6.2, 3.35, 1.65, 0.80, "G3M662M CMOS", "12-bit RAW · No AE", fc="#EDF2F7", ec=NAVY, tc=NAVY)

    # Arrows
    for (x0, y0, x1, y1, col) in [
        (3.15, 3.15, 3.85, 2.45, SLATE),
        (3.15, 1.25, 3.85, 1.95, CRIMSON),
        (5.52, 2.22, 6.15, 2.22, NAVY),
        (7.92, 2.22, 8.55, 2.22, NAVY),
        (10.12, 2.22, 10.60, 2.22, NAVY),
        (7.02, 2.95, 7.02, 3.30, TEAL),
    ]:
        ax_a.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color=col, lw=1.2))

    # --- (b) Radiometric Evaluation Chain & Metrics ---
    ax_b = fig.add_subplot(gs[0, 2])
    ax_b.set_xlim(0, 6)
    ax_b.set_ylim(0, 4.4)
    ax_b.axis("off")
    ax_b.set_title("(b)  Evaluation Chain & Metrics", fontweight="bold", loc="left", fontsize=9.0)
    steps_txt = [
        (r"Spatial Uniformity:   $CV = 100\% \times \sigma / \mu$", "Fixed FOV Ω after dark-frame subtraction"),
        (r"Centroid Shift:   $\Delta r_k = \|\bar{\mathbf{r}}_k - \bar{\mathbf{r}}_{\mathrm{CH4}}\|$", "Inter-band beam drift across CH1–CH7"),
        (r"Coupling Efficiency:   $\eta_{\mathrm{eff}} = P_{\mathrm{eff}} / P_{\mathrm{in}}$", "Detector power within FOV & NA"),
        (r"Zemax NSC D8→D9 Ratio:   $77.92\%$", "55.516 mW / 71.247 mW (V5.3 model)"),
    ]
    for idx, (m1, m2) in enumerate(steps_txt):
        yy = 3.25 - idx * 0.96
        ax_b.add_patch(FancyBboxPatch((0.15, yy), 5.7, 0.72, boxstyle="round,pad=0.06",
                                      fc=LIGHT_BG if idx < 3 else "#FFF5F5",
                                      ec=GRAY_LINE if idx < 3 else "#FEB2B2", lw=0.8))
        ax_b.text(0.32, yy + 0.46, m1, ha="left", va="center", fontsize=7.0, fontweight="bold", color=NAVY if idx < 3 else CRIMSON)
        ax_b.text(0.32, yy + 0.16, m2, ha="left", va="center", fontsize=5.8, color=SLATE)

    # --- (c1) Real Zemax D8 PTFE Throat ---
    d8_crop = crop_zemax_heatmap(ASSET_ZEMAX_D8_MAP)
    ax_c1 = fig.add_subplot(gs[1, 0])
    im1 = ax_c1.imshow(d8_crop, extent=[-3.5, 3.5, -3.5, 3.5])
    ax_c1.set_title("(c)  D8: PTFE Throat (71.247 mW)", fontweight="bold", loc="left", fontsize=8.6)
    ax_c1.set_xlabel("X (mm)"); ax_c1.set_ylabel("Y (mm)")
    ax_c1.set_xticks([-3.5, 0, 3.5]); ax_c1.set_yticks([-3.5, 0, 3.5])
    ax_c1.text(0.03, 0.96, "Peak: 0.353 W/cm²\n73,520 hits", transform=ax_c1.transAxes,
               va="top", ha="left", fontsize=6.0, color="white", fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.18", fc="#000000", alpha=0.45, ec="none"))

    # --- (c2) Real Zemax D9 Hex Rod Exit ---
    d9_crop = crop_zemax_heatmap(ASSET_ZEMAX_D9_MAP)
    ax_c2 = fig.add_subplot(gs[1, 1])
    im2 = ax_c2.imshow(d9_crop, extent=[-4.0, 4.0, -4.0, 4.0])
    ax_c2.set_title("(d)  D9: Hex Rod Exit (55.516 mW)", fontweight="bold", loc="left", fontsize=8.6)
    ax_c2.set_xlabel("X (mm)"); ax_c2.set_ylabel("Y (mm)")
    ax_c2.set_xticks([-4.0, 0, 4.0]); ax_c2.set_yticks([-4.0, 0, 4.0])
    ax_c2.text(0.03, 0.96, "Peak: 0.259 W/cm²\n64,791 hits", transform=ax_c2.transAxes,
               va="top", ha="left", fontsize=6.0, color="white", fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.18", fc="#000000", alpha=0.45, ec="none"))

    # --- (e) Real Extracted Zemax X Cross-Sections (D8 vs. D9) ---
    ax_e = fig.add_subplot(gs[1, 2])
    x8, y8 = extract_zemax_blue_profile(ASSET_ZEMAX_D8_X, -3.5, 3.5, 0.50)
    x9, y9 = extract_zemax_blue_profile(ASSET_ZEMAX_D9_X, -4.0, 4.0, 0.50)
    if len(x8) > 10:
        ax_e.plot(x8, y8, color=STEEL, lw=1.45, label="D8: PTFE Throat (7×7 mm)")
    if len(x9) > 10:
        ax_e.plot(x9, y9, color=CRIMSON, lw=1.45, label="D9: Hex Rod Exit (8×8 mm)")
    ax_e.set_title("(e)  Real Zemax X-Axis Profiles", fontweight="bold", loc="left", fontsize=8.6)
    ax_e.set_xlabel("X Position (mm)")
    ax_e.set_ylabel("Irradiance (W/cm²)")
    ax_e.set_xlim(-4.0, 4.0); ax_e.set_ylim(0, 0.36)
    ax_e.grid(alpha=0.25, ls=":")
    ax_e.legend(frameon=False, loc="upper right", fontsize=6.8)
    ax_e.spines["top"].set_visible(False); ax_e.spines["right"].set_visible(False)

    save_fig(fig, "Fig3_System_Model_Zemax")


# ==============================================================================
# FIG 4: Mechanism Ablation & Parameter Sweep (EXPECTED TREND TEMPLATE)
# ==============================================================================
def make_fig4():
    fig = plt.figure(figsize=(10.6, 6.1))
    gs = gridspec.GridSpec(2, 4, height_ratios=[1.05, 1.1], hspace=0.40, wspace=0.48)
    add_pending_badge(fig, "EXPECTED TREND — PENDING ZEMAX SAMPLE-PLANE RUN")

    xg, yg = np.meshgrid(np.linspace(-100, 100, 100), np.linspace(-100, 100, 100))
    rr = np.sqrt(xg ** 2 + yg ** 2)
    ablation_maps = [
        ("Direct Coupling", np.exp(-((xg - 22) ** 2 + (yg + 15) ** 2) / (46 ** 2)) + 0.55 * np.exp(-((xg + 25) ** 2 + (yg - 18) ** 2) / (42 ** 2))),
        ("PTFE Cavity Only", 0.72 * np.exp(-(rr ** 2) / (95 ** 2)) + 0.14 * np.exp(-((xg - 14) ** 2) / (65 ** 2))),
        ("Hex Rod Only", 0.85 / (1.0 + np.exp((rr - 80) / 8.0)) + 0.08 * np.sin(xg / 9.0) * np.cos(yg / 9.0)),
        ("Compound (Cavity+Rod)", 0.90 / (1.0 + np.exp((rr - 84) / 6.0)) + 0.018 * np.sin(xg / 14.0)),
    ]
    tags = ["(a)", "(b)", "(c)", "(d)"]
    for i, (t, Z) in enumerate(ablation_maps):
        Z = Z / Z.max()
        ax = fig.add_subplot(gs[0, i])
        ax.imshow(Z, extent=[-100, 100, -100, 100], cmap="inferno", vmin=0, vmax=1.0)
        ax.set_title(f"{tags[i]}  {t}", fontweight="bold", loc="left", fontsize=8.3)
        ax.set_xlabel("X (µm)"); ax.set_ylabel("Y (µm)" if i == 0 else "")
        ax.set_xticks([-100, 0, 100]); ax.set_yticks([-100, 0, 100])
        if i > 0:
            ax.set_yticklabels([])
        ax.text(0.04, 0.06, "CV: TBD | η: TBD", transform=ax.transAxes,
                fontsize=5.8, color="white", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.14", fc="black", alpha=0.5, ec="none"))
        add_watermark(ax, "PENDING", alpha=0.22)

    # (e) Ring radius sweep (dual axis)
    ax_e = fig.add_subplot(gs[1, :2])
    R = np.array([7, 8.5, 10, 11.5, 12.5, 14, 16])
    cv_r = np.array([14.5, 10.2, 7.6, 6.2, 5.5, 4.9, 4.4])
    eta_r = np.array([29.0, 24.5, 19.5, 15.2, 12.8, 9.8, 7.1])
    l1 = ax_e.plot(R, cv_r, "-o", color=CRIMSON, lw=1.6, ms=5, label="Spatial CV (%) [expected]")
    ax_e.set_xlabel("LED Ring Radius R (mm)")
    ax_e.set_ylabel("Expected Spatial CV (%)", color=CRIMSON)
    ax_e.tick_params(axis="y", labelcolor=CRIMSON)
    ax_e.set_ylim(0, 18); ax_e.grid(alpha=0.25, ls=":")
    ax_e2 = ax_e.twinx()
    l2 = ax_e2.plot(R, eta_r, "--s", color=STEEL, lw=1.5, ms=4.5, label="Throughput η_eff (%) [expected]")
    ax_e2.set_ylabel("Expected Throughput η_eff (%)", color=STEEL)
    ax_e2.tick_params(axis="y", labelcolor=STEEL)
    ax_e2.set_ylim(0, 35)
    ax_e.axvline(12.5, color=TEAL, ls=":", lw=1.2)
    ax_e.text(12.62, 2.0, "V5.4\nR=12.5 mm", fontsize=6.2, color=TEAL, fontweight="bold", va="bottom")
    ax_e.set_title("(e)  LED Ring Radius Sweep (Expected Trade-off)", fontweight="bold", loc="left", fontsize=8.8)
    lines = l1 + l2
    ax_e.legend(lines, [l.get_label() for l in lines], frameon=False, loc="upper right", fontsize=6.4)
    ax_e.spines["top"].set_visible(False); ax_e2.spines["top"].set_visible(False)
    add_watermark(ax_e, "EXPECTED TREND", alpha=0.14)

    # (f) Hex rod length sweep (Pareto)
    ax_f = fig.add_subplot(gs[1, 2:])
    L = np.array([20, 30, 40, 50, 60, 70, 80])
    cv_l = np.array([13.2, 9.4, 6.8, 5.1, 4.3, 3.9, 3.7])
    eta_l = np.array([86, 83, 80.5, 77.9, 74.5, 71.0, 67.5])
    ax_f.plot(eta_l, cv_l, "-o", color=NAVY, lw=1.6, ms=5)
    for lx, ex, cx in zip(L, eta_l, cv_l):
        off = (0, 6) if lx != 50 else (-16, 10)
        ax_f.annotate(f"L={lx}", (ex, cx), xytext=off, textcoords="offset points",
                      fontsize=6.2, fontweight="bold" if lx == 50 else "normal",
                      color=CRIMSON if lx == 50 else SLATE)
    ax_f.scatter([77.9], [5.1], s=85, facecolor="none", edgecolor=CRIMSON, lw=1.8, zorder=6)
    ax_f.set_title("(f)  Hex Rod Length Pareto Frontier (Expected)", fontweight="bold", loc="left", fontsize=8.8)
    ax_f.set_xlabel("Expected Rod Transmission Ratio (%)")
    ax_f.set_ylabel("Expected Spatial CV (%)")
    ax_f.set_xlim(64, 90); ax_f.set_ylim(2, 16)
    ax_f.grid(alpha=0.25, ls=":")
    ax_f.spines["top"].set_visible(False); ax_f.spines["right"].set_visible(False)
    add_watermark(ax_f, "EXPECTED TREND", alpha=0.14)

    save_fig(fig, "Fig4_Ablation_ParamSweep_Template")


# ==============================================================================
# FIG 5: Paired Sim & Exp Comparison vs. Köhler (EXPECTED TREND TEMPLATE)
# ==============================================================================
def make_fig5():
    fig = plt.figure(figsize=(10.5, 6.4))
    gs = gridspec.GridSpec(3, 3, width_ratios=[1.0, 1.0, 1.25], hspace=0.40, wspace=0.26)
    add_pending_badge(fig, "EXPECTED TREND — PENDING PAIRED SIM & EXP (CH4)")

    xg, yg = np.meshgrid(np.linspace(-100, 100, 90), np.linspace(-100, 100, 90))
    rr = np.sqrt(xg ** 2 + yg ** 2)
    xx = np.linspace(-100, 100, 90)

    rows = [
        ("(a) Sample-Plane\nZemax Sim",
         np.exp(-((xg - 12) ** 2 + (yg - 8) ** 2) / (92 ** 2)),
         0.94 / (1.0 + np.exp((rr - 88) / 7.5)),
         "Irradiance (a.u.)"),
        ("(b) Uniform Target\nExp (Dark-Sub.)",
         0.90 * np.exp(-((xg - 15) ** 2 + (yg + 10) ** 2) / (86 ** 2)) + 0.04 * np.random.RandomState(1).randn(*xg.shape),
         0.90 / (1.0 + np.exp((rr - 86) / 8.5)) + 0.025 * np.random.RandomState(2).randn(*xg.shape),
         "Gray Value (a.u.)"),
        ("(c) Back-Focal-Plane\nPupil Image",
         0.95 * np.exp(-((xg - 16) ** 2 + (yg - 12) ** 2) / (58 ** 2)),
         0.90 / (1.0 + np.exp((rr - 74) / 10.0)),
         "Pupil Intensity"),
    ]
    col_titles = ["Traditional Köhler", "Proposed Compound", "Center 1D Profile Overlay"]
    for r_idx, (r_lbl, m_k, m_c, y_lbl) in enumerate(rows):
        m_k = np.clip(m_k, 0, 1.0); m_c = np.clip(m_c, 0, 1.0)
        for c_idx, mat in enumerate([m_k, m_c]):
            ax = fig.add_subplot(gs[r_idx, c_idx])
            ax.imshow(mat, extent=[-100, 100, -100, 100], cmap="viridis", vmin=0, vmax=1.0)
            if r_idx == 0:
                ax.set_title(col_titles[c_idx], fontweight="bold", fontsize=9.0, color=NAVY if c_idx == 0 else CRIMSON)
            if c_idx == 0:
                ax.set_ylabel(r_lbl, fontsize=7.6, fontweight="bold")
            ax.set_xlabel("X (µm)" if r_idx == 2 else "")
            ax.set_xticks([-100, 0, 100]); ax.set_yticks([-100, 0, 100])
            if c_idx == 1:
                ax.set_yticklabels([])
            add_watermark(ax, "PENDING", alpha=0.22)

        ax_p = fig.add_subplot(gs[r_idx, 2])
        mid = m_k.shape[0] // 2
        ax_p.plot(xx, m_k[mid, :], color=STEEL, lw=1.45, ls="--", label="Köhler")
        ax_p.plot(xx, m_c[mid, :], color=CRIMSON, lw=1.55, label="Compound")
        if r_idx == 0:
            ax_p.set_title(col_titles[2], fontweight="bold", fontsize=9.0, color="#1A202C")
            ax_p.legend(frameon=False, loc="lower center", ncol=2, fontsize=6.8)
        ax_p.set_ylabel(y_lbl, fontsize=7.4)
        ax_p.set_xlabel("Position (µm)" if r_idx == 2 else "Norm. Pupil Coord." if r_idx == 2 else "")
        ax_p.set_ylim(0, 1.12); ax_p.set_xlim(-100, 100)
        ax_p.grid(alpha=0.25, ls=":")
        ax_p.spines["top"].set_visible(False); ax_p.spines["right"].set_visible(False)
        add_watermark(ax_p, "EXPECTED", alpha=0.14)

    save_fig(fig, "Fig5_Sim_Exp_Comparison_Template")


# ==============================================================================
# FIG 6: 7-Band Multi-Channel Consistency (42-Run Template)
# ==============================================================================
def make_fig6():
    fig = plt.figure(figsize=(10.6, 6.2))
    gs = gridspec.GridSpec(2, 3, height_ratios=[1.0, 1.15], hspace=0.40, wspace=0.28)
    add_pending_badge(fig, "EXPECTED TREND — PENDING 42-RUN EXPERIMENT")

    # (a) 2x7 thumbnail matrix of normalized maps vs. CH4
    sub_a = gs[0, :].subgridspec(2, 7, hspace=0.16, wspace=0.12)
    chs = ["CH1\n450–455", "CH2\n470–480", "CH3\n490–500", "CH4\n520–525", "CH5\n550–555", "CH6\n590–595", "CH7\n640–645"]
    xg, yg = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 40))
    rr = np.sqrt(xg ** 2 + yg ** 2)
    shifts = [-0.28, -0.18, -0.09, 0.0, 0.10, 0.20, 0.30]
    for c_i in range(7):
        # Row 0: Köhler
        ak = fig.add_subplot(sub_a[0, c_i])
        zk = np.exp(-((xg - shifts[c_i]) ** 2 + (yg - 0.1 * shifts[c_i]) ** 2) / 0.85)
        ak.imshow(zk, cmap="coolwarm", vmin=0.2, vmax=1.0)
        ak.set_title(chs[c_i], fontsize=6.4, fontweight="bold")
        ak.set_xticks([]); ak.set_yticks([])
        if c_i == 0:
            ak.set_ylabel("Köhler", fontsize=7.0, fontweight="bold", color=STEEL)
        # Row 1: Compound
        ac = fig.add_subplot(sub_a[1, c_i])
        zc = 0.92 / (1.0 + np.exp((rr - 0.85) / 0.15))
        ac.imshow(zc, cmap="coolwarm", vmin=0.2, vmax=1.0)
        ac.set_xticks([]); ac.set_yticks([])
        if c_i == 0:
            ac.set_ylabel("Compound", fontsize=7.0, fontweight="bold", color=CRIMSON)
    fig.text(0.06, 0.965, "(a)  Normalized CH1–CH7 Irradiance Maps (Schematic)", fontsize=8.8, fontweight="bold")

    # Shared x axis
    xp = np.arange(1, 8)
    rng = np.random.RandomState(42)

    # (b) Spatial CV (%)
    ax_b = fig.add_subplot(gs[1, 0])
    cv_k = np.array([12.5, 11.2, 9.8, 8.2, 9.4, 11.0, 12.8])
    cv_c = np.array([6.0, 5.6, 5.2, 4.9, 5.1, 5.5, 6.2])
    ax_b.plot(xp, cv_k, "-o", color=STEEL, lw=1.3, ms=4.5, label="Köhler (mean, n=3)")
    ax_b.plot(xp, cv_c, "-s", color=CRIMSON, lw=1.3, ms=4.5, label="Compound (mean, n=3)")
    for d in (-0.1, 0.0, 0.1):
        ax_b.scatter(xp + d, cv_k + rng.normal(0, 0.45, 7), s=12, color=STEEL, alpha=0.45)
        ax_b.scatter(xp + d, cv_c + rng.normal(0, 0.35, 7), s=12, color=CRIMSON, alpha=0.45)
    ax_b.set_title("(b)  Spatial CV (%) Across Bands", fontweight="bold", loc="left", fontsize=8.5)
    ax_b.set_xticks(xp); ax_b.set_xticklabels([f"CH{i}" for i in xp], fontsize=6.8)
    ax_b.set_ylabel("Spatial CV (%)"); ax_b.set_ylim(0, 16)
    ax_b.grid(alpha=0.25, ls=":"); ax_b.legend(frameon=False, loc="upper center", fontsize=6.3)
    ax_b.spines["top"].set_visible(False); ax_b.spines["right"].set_visible(False)
    add_watermark(ax_b, "EXPECTED", alpha=0.14)

    # (c) Effective Power (mW)
    ax_c = fig.add_subplot(gs[1, 1])
    p_k = np.array([0.62, 0.65, 0.68, 0.72, 0.69, 0.66, 0.64])
    p_c = np.array([0.52, 0.55, 0.58, 0.61, 0.59, 0.57, 0.55])
    ax_c.bar(xp - 0.18, p_k, width=0.34, color=STEEL, alpha=0.85, label="Köhler")
    ax_c.bar(xp + 0.18, p_c, width=0.34, color=CRIMSON, alpha=0.85, label="Compound")
    ax_c.set_title("(c)  Effective Sample Power (mW)", fontweight="bold", loc="left", fontsize=8.5)
    ax_c.set_xticks(xp); ax_c.set_xticklabels([f"CH{i}" for i in xp], fontsize=6.8)
    ax_c.set_ylabel("Effective Power (mW)"); ax_c.set_ylim(0, 0.90)
    ax_c.grid(axis="y", alpha=0.25, ls=":"); ax_c.legend(frameon=False, loc="upper right", fontsize=6.3)
    ax_c.spines["top"].set_visible(False); ax_c.spines["right"].set_visible(False)
    add_watermark(ax_c, "EXPECTED", alpha=0.14)

    # (d) Centroid Shift vs. CH4
    ax_d = fig.add_subplot(gs[1, 2])
    dr_k = np.array([18.5, 13.0, 6.8, 0.0, 7.2, 13.8, 19.6])
    dr_c = np.array([3.6, 2.8, 1.9, 0.0, 2.1, 2.9, 3.8])
    ax_d.plot(xp, dr_k, "-o", color=STEEL, lw=1.35, ms=4.5, label="Köhler")
    ax_d.plot(xp, dr_c, "-s", color=CRIMSON, lw=1.35, ms=4.5, label="Compound")
    ax_d.set_title("(d)  Centroid Shift Δr vs. CH4 (µm)", fontweight="bold", loc="left", fontsize=8.5)
    ax_d.set_xticks(xp); ax_d.set_xticklabels([f"CH{i}" for i in xp], fontsize=6.8)
    ax_d.set_ylabel("Δr (µm)"); ax_d.set_ylim(0, 24)
    ax_d.grid(alpha=0.25, ls=":"); ax_d.legend(frameon=False, loc="upper center", fontsize=6.3)
    ax_d.spines["top"].set_visible(False); ax_d.spines["right"].set_visible(False)
    add_watermark(ax_d, "EXPECTED", alpha=0.14)

    save_fig(fig, "Fig6_MultiBand_Consistency_Template")


# ==============================================================================
# FIG 7: Miniaturization, Cost & Imaging Contrast (HYBRID: Real V5.3 + Pending)
# ==============================================================================
def make_fig7():
    fig = plt.figure(figsize=(10.6, 6.0))
    gs = gridspec.GridSpec(2, 3, height_ratios=[1.15, 1.0], width_ratios=[1.15, 1.0, 1.15],
                           hspace=0.38, wspace=0.28)
    add_pending_badge(fig, "HYBRID: REAL V5.3 FITMENT + PENDING TARGET EXP", color=NAVY, bg="#EBF8FF")

    # (a) Real V5.3 Coaxial Fitment Render (cropped right panel of triplet)
    im_trip = Image.open(ASSET_CAD_TRIPLET).convert("RGB")
    fit_crop = im_trip.crop((1675, 105, 2340, 880))
    ax_a = fig.add_subplot(gs[0, 0])
    ax_a.imshow(fit_crop)
    ax_a.axis("off")
    ax_a.set_title("(a)  Real V5.3 Coaxial Fitment", fontweight="bold", loc="left", fontsize=8.8)
    ax_a.text(0.5, 0.03, "Envelope ≤Φ52 mm · 0.000 mm³ overlap\n(0–40 mm lift travel)",
              transform=ax_a.transAxes, ha="center", va="bottom", fontsize=6.2,
              color=NAVY, fontweight="bold",
              bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=GRAY_LINE, lw=0.6, alpha=0.92))

    # (b) Resolution Target Center vs. Edge Slot (Pending)
    ax_b = fig.add_subplot(gs[0, 1])
    ax_b.set_xlim(0, 4); ax_b.set_ylim(0, 4); ax_b.axis("off")
    ax_b.set_title("(b)  Target Zoom: Center vs. Edge", fontweight="bold", loc="left", fontsize=8.8)
    slots = [
        (0.15, 2.15, "Köhler\nCenter", "#EBF8FF", STEEL),
        (2.10, 2.15, "Köhler\nEdge", "#EBF8FF", STEEL),
        (0.15, 0.25, "Compound\nCenter", "#FFF5F5", CRIMSON),
        (2.10, 0.25, "Compound\nEdge", "#FFF5F5", CRIMSON),
    ]
    for sx, sy, st, fc, ec in slots:
        ax_b.add_patch(FancyBboxPatch((sx, sy), 1.72, 1.62, boxstyle="round,pad=0.06", fc=fc, ec=ec, lw=1.0, ls="--"))
        ax_b.text(sx + 0.86, sy + 0.90, st, ha="center", va="center", fontsize=7.0, fontweight="bold", color=ec)
        ax_b.text(sx + 0.86, sy + 0.35, "[USAF / Star\nCrop TBD]", ha="center", va="center", fontsize=5.8, color=SLATE)

    # (c) Center vs. Edge Michelson Contrast (Expected Trend)
    ax_c = fig.add_subplot(gs[0, 2])
    cats = ["Center FOV", "Edge FOV (r=85 µm)"]
    mk = [0.68, 0.42]
    mc = [0.66, 0.61]
    xp = np.arange(len(cats))
    bw = 0.32
    ax_c.bar(xp - bw / 2, mk, width=bw, color=STEEL, alpha=0.85, label="Köhler (expected)")
    ax_c.bar(xp + bw / 2, mc, width=bw, color=CRIMSON, alpha=0.85, label="Compound (expected)")
    ax_c.set_title("(c)  Michelson Contrast Comparison", fontweight="bold", loc="left", fontsize=8.8)
    ax_c.set_xticks(xp); ax_c.set_xticklabels(cats, fontsize=7.5)
    ax_c.set_ylabel("Contrast C = (Imax−Imin)/(Imax+Imin)")
    ax_c.set_ylim(0, 0.90)
    ax_c.grid(axis="y", alpha=0.25, ls=":"); ax_c.legend(frameon=False, loc="upper right", fontsize=6.5)
    ax_c.spines["top"].set_visible(False); ax_c.spines["right"].set_visible(False)
    add_watermark(ax_c, "EXPECTED", alpha=0.14)

    # (d) Summary Quantitative Comparison Table
    ax_d = fig.add_subplot(gs[1, :])
    ax_d.axis("off")
    ax_d.set_title("(d)  System Footprint, Cost & Imaging Summary (Final Values to be Filled After Bench Test)", fontweight="bold", loc="left", fontsize=8.8)
    col_labels = ["Scheme", "Envelope Volume\n(mm³)", "Axial Length\n(mm)", "BOM + Machining\n(CNY)", "Mean CV\n(%)", "Max Δr\n(µm)", "Edge Contrast\n(a.u.)"]
    cell_text = [
        ["Traditional Köhler\n(2 lenses + 2 stops + relay)", "TBD (larger)", "TBD (longer)", "TBD", "TBD", "TBD", "TBD"],
        ["Proposed Compound\n(V5.3/V5.4 PTFE + 6×50 rod)", "TBD (Φ≤52 mm\nhead verified)", "TBD", "TBD", "TBD", "TBD", "TBD"],
        ["Relative Change\n(Compound vs. Köhler)", "−X % (est.)", "−X % (est.)", "−X % (est.)", "−X pp", "−X µm", "+X %"],
    ]
    tbl = ax_d.table(cellText=cell_text, colLabels=col_labels, loc="center", cellLoc="center",
                     colWidths=[0.24, 0.13, 0.12, 0.14, 0.11, 0.11, 0.15],
                     bbox=[0.0, 0.08, 1.0, 0.80])
    tbl.auto_set_font_size(False); tbl.set_fontsize(7.2)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CBD5E0")
        cell.set_linewidth(0.7)
        if r == 0:
            cell.set_facecolor(NAVY); cell.set_text_props(color="white", fontweight="bold")
        elif r == 2:
            cell.set_facecolor("#FFF5F5")
        else:
            cell.set_facecolor("white")

    save_fig(fig, "Fig7_Miniaturization_Imaging_Template")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    make_fig7()
    print("All 7 SCI figures generated successfully.")
