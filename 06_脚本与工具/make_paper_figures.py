# -*- coding: utf-8 -*-
"""生成论文主图：Fig.1 概念图 & Fig.7 算法流程图（中英双语）"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Polygon
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
OUT = r"E:\比赛\挑战杯\01_技术方案_V3\论文规划\图"
os.makedirs(OUT, exist_ok=True)

BLUE   = ("#DDEBF7", "#2E75B6")
GREEN  = ("#E2EFDA", "#548235")
GREY   = ("#EDEDED", "#595959")
ORANGE = ("#FCE4D6", "#C55A11")
GOLD   = ("#FFF2CC", "#BF9000")
PURPLE = ("#E4DFEC", "#7030A0")

def setup(lang):
    if lang == "zh":
        matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
    else:
        matplotlib.rcParams["font.sans-serif"] = ["Arial"]
    matplotlib.rcParams["axes.unicode_minus"] = False

def box(ax, x0, y0, x1, y1, text, fc="#ffffff", ec="#333333", fs=10, bold=False,
        dashed=False, lw=1.3, va="center", color="#111111", ha="center", radius=1.0):
    p = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                       boxstyle=f"round,pad=0,rounding_size={radius}",
                       fc=fc, ec=ec, lw=lw,
                       linestyle=(0, (4, 3)) if dashed else "-", zorder=2)
    ax.add_patch(p)
    ax.text((x0 + x1) / 2 if ha == "center" else x0 + 0.8,
            (y0 + y1) / 2 if va == "center" else y1 - 0.8,
            text, ha=ha, va=va, fontsize=fs, color=color,
            fontweight="bold" if bold else "normal", zorder=3)

def arr(ax, p1, p2, color="#444444", ls="-", lw=1.4, ms=9, style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                                 lw=lw, color=color, linestyle=ls,
                                 shrinkA=0, shrinkB=0, zorder=1))

def lin(ax, p1, p2, color="#444444", ls="-", lw=1.3):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, ls=ls, lw=lw, zorder=1)

# ----------------------------------------------------------------------------
# Fig.1 概念图
# ----------------------------------------------------------------------------
def make_concept(lang):
    setup(lang)
    zh = lang == "zh"
    T = dict(
        a="(a) Coaxial optical architecture and 7-band illumination module" if not zh else "(a) 同轴光路架构与七波段照明模组",
        b="(b) Non-uniform seven-band spectral encoding and 7-frame acquisition" if not zh else "(b) 非均匀七波段光谱编码与 7 帧采集",
        c="(c) Physics-guided reconstruction and outputs" if not zh else "(c) 物理引导重建与输出",
        cam=("Monochrome camera\nToupTek G3M662M (IMX662)\n960×960 ROI · 0.148 µm/px" if not zh
             else "单色相机\nToupTek G3M662M (IMX662)\n960×960 ROI · 0.148 µm/px"),
        tube=("1× coaxial imaging tube\n50:50 beam splitter · f = 200 mm" if not zh
              else "1× 同轴成像镜筒\n50:50 分束镜 · f = 200 mm"),
        bs=("50:50\nBS" if not zh else "50:50\n分束镜"),
        obj=("Dispersion objective*\n19.6× · NA 0.44 · 450–650 nm\naxial focal shift 199.08 µm\nWD 1.783–1.982 mm" if not zh
             else "色散物镜*\n19.6× · NA 0.44 · 450–650 nm\n轴向色焦移 199.08 µm\n工作距 1.783–1.982 mm"),
        src=("7-band coaxial illuminator\n16 LEDs · dual-ring 180° symmetric\nPTFE cone cavity + hex quartz rod\nconjugate 45° micro-grid (optional)" if not zh
             else "七波段同轴照明模组\n16 颗 LED · 双环 180° 对称\nPTFE 锥形积分腔 + 正六角石英棒\n共轭 45° 微网格（可选）"),
        samp=("Sample\ngauge block / PCB / wafer" if not zh else "样品\n量块 / PCB / 晶圆"),
        fn=("* Commercial off-the-shelf dispersion objective; parameters from calibration." if not zh
            else "* 色散物镜为外购选型件，参数取自标定。"),
        ill="Illumination" if not zh else "照明",
        img="Imaging" if not zh else "成像",
        zrng="Z range: 199 µm\n(−129 … +70 µm)" if not zh else "Z 量程 199 µm\n(−129 … +70 µm)",
        acq=("7 frames ≤ 0.2 s (≈5–6 Hz)\nsoftware sequential switching · rolling shutter · first-frame discard · no hard trigger" if not zh
             else "7 帧 ≤ 0.2 s（≈5–6 Hz）\n软件顺序切灯 · 卷帘快门 · 首帧丢弃 · 无需硬触发"),
        dz="Δz ≈ 28.4 µm / channel" if not zh else "每通道 Δz ≈ 28.4 µm",
        cal=("Calibration (.ccal)\naxial z(λ) curve\nlateral chromatic ≈3%\nchannel intensity\nPSF / noise floor" if not zh
             else "标定 (.ccal)\n轴向 z(λ) 曲线\n横向色差 ≈3%\n通道光强\nPSF / 噪声底"),
        fm=("Focus measure\nband-pass energy\nσ = 24 px truncation\n7-D focus vector" if not zh
            else "焦点测度\n带通能量\nσ = 24 px 截断\n7 维焦点向量"),
        inv=("Depth inversion\n7-D PSF template matching\n(Hellinger LS + parabolic)\nconfidence" if not zh
             else "深度反演\n7 维 PSF 模板匹配\n(Hellinger 最小二乘 + 抛物线)\n置信度"),
        post=("Post-processing\nmedian outlier removal\nmembrane inpainting\nguided filter" if not zh
              else "后处理\n中值去孤立点\n调和膜插值\n引导滤波"),
        outs=("Outputs\nEDOF image\ndepth map (µm)\ntrue color (CIE 1931)\n3D point cloud" if not zh
              else "输出\nEDOF 图像\n深度图 (µm)\n真彩 (CIE 1931)\n三维点云"),
        hyb=("Active–passive hybrid option\nconjugate 45° micro-grid · dual-pass |OTF|² gating" if not zh
             else "主被动混合可选\n共轭 45° 微网格 · 双程 |OTF|² 选通"),
        met=("199 µm DOF (≈57×) · MAE 3.39 µm (synthetic 960²) · ≈4.4 s / frame" if not zh
             else "199 µm 景深（≈57×）· MAE 3.39 µm（合成数据 960²）· ≈4.4 s/帧"),
    )
    bands = [("CH1", "450–469", "459", "19", "−129…−100"), ("CH2", "469–489", "479", "20", "−100…−72"),
             ("CH3", "489–511", "500", "23", "−72…−43"), ("CH4", "511–537", "524", "25", "−43…−15"),
             ("CH5", "537–566", "551", "30", "−15…+13"), ("CH6", "566–602", "583", "36", "+13…+42"),
             ("CH7", "602–650", "624", "48", "+42…+70")]
    bcol = ["#3B6FD4", "#3F8FD6", "#27A7C9", "#3FA84A", "#93B52B", "#D99A1E", "#D64535"]
    btxt = ["white"] * 5 + ["#1a1a1a", "white"]

    fig = plt.figure(figsize=(17, 11.6), dpi=200)

    # ---- (a) optical architecture ----
    ax = fig.add_axes([0.015, 0.43, 0.47, 0.55]); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    ax.text(50, 98, T["a"], ha="center", va="top", fontsize=12, fontweight="bold")
    box(ax, 30, 82, 70, 94, T["cam"], *GREY, fs=8.6)
    box(ax, 28, 70, 72, 79, T["tube"], *BLUE, fs=8.8)
    box(ax, 36, 58, 64, 67, T["bs"], *BLUE, fs=8.4)
    box(ax, 2, 55, 31, 74, T["src"], *GREEN, fs=7.9)
    box(ax, 36, 40, 64, 52, T["obj"], *PURPLE, fs=8.4)
    # sample steps
    xs = np.linspace(14, 86, 5); ys = [22, 26, 24.5, 30, 27.5]
    poly = [(14, 20)] + [(x, y) for x, y in zip(xs, ys)] + [(86, 20)]
    ax.add_patch(Polygon(poly, closed=True, fc="#D9D9D9", ec="#333333", lw=1.3, zorder=2))
    ax.text(50, 16.5, T["samp"], ha="center", va="top", fontsize=8.8)
    arr(ax, (50, 82), (50, 79), style="-|>")
    arr(ax, (50, 70), (50, 67))
    arr(ax, (50, 58), (50, 52))
    arr(ax, (50, 40), (50, 33.5))
    arr(ax, (31, 63.5), (36, 63.5), color="#C55A11")
    ax.text(33.5, 66.5, T["ill"], fontsize=7.2, color="#C55A11", ha="center")
    arr(ax, (54.5, 67), (54.5, 70), color="#2E75B6")
    ax.text(57.2, 68.3, T["img"], fontsize=7.2, color="#2E75B6", ha="left")
    # illumination/imaging dashed path side arrows
    arr(ax, (43, 58), (43, 52), color="#C55A11", ls=(0, (3, 2)))
    arr(ax, (43, 40), (43, 32.5), color="#C55A11", ls=(0, (3, 2)))
    arr(ax, (57, 32.5), (57, 40), color="#2E75B6", ls=(0, (3, 2)))
    arr(ax, (57, 52), (57, 58), color="#2E75B6", ls=(0, (3, 2)))
    # z range
    arr(ax, (90, 20), (90, 31), color="#C55A11", style="<|-|>", ms=7)
    ax.text(92, 25.5, T["zrng"], fontsize=7.4, ha="left", va="center", color="#C55A11")
    ax.text(50, 4, T["fn"], ha="center", va="bottom", fontsize=7.6, color="#555555", style="italic")

    # ---- (b) spectral encoding ----
    ax = fig.add_axes([0.505, 0.43, 0.48, 0.55]); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    ax.text(50, 98, T["b"], ha="center", va="top", fontsize=12, fontweight="bold")
    x0, w, gap = 2.0, 12.6, 1.5
    for i, (ch, rng, c, bw, dep) in enumerate(bands):
        x = x0 + i * (w + gap)
        box(ax, x, 42, x + w, 82, "", fc=bcol[i], ec="#333333", fs=8, lw=1.1)
        ax.text(x + w / 2, 78.5, ch, ha="center", va="center", fontsize=10.5, fontweight="bold", color=btxt[i])
        ax.text(x + w / 2, 71.5, f"{c} nm", ha="center", va="center", fontsize=9.2, color=btxt[i], fontweight="bold")
        ax.text(x + w / 2, 63, rng + " nm", ha="center", va="center", fontsize=7.6, color=btxt[i])
        ax.text(x + w / 2, 55, f"bw {bw} nm" if not zh else f"带宽 {bw} nm", ha="center", va="center", fontsize=7.2, color=btxt[i])
        ax.text(x + w / 2, 47, dep.replace("…", "…"), ha="center", va="center", fontsize=6.9, color=btxt[i])
    # depth axis
    arr(ax, (2, 36), (98, 36), color="#666666", style="<|-|>", ms=7)
    for i, (ch, rng, c, bw, dep) in enumerate(bands):
        x = x0 + i * (w + gap)
        lin(ax, (x + w / 2, 42), (x + w / 2, 37.5), color="#666666", ls=":")
    ax.text(50, 31.5, "depth segment per channel / µm (total 199 µm)" if not zh else "每通道负责高度段 / µm（合计 199 µm）",
            ha="center", va="center", fontsize=8.2, color="#333333")
    ax.text(50, 25, T["dz"], ha="center", va="center", fontsize=8.6, fontweight="bold", color="#333333")
    box(ax, 2, 8, 98, 20, T["acq"], *GOLD, fs=8.7)

    # ---- (c) reconstruction pipeline ----
    ax = fig.add_axes([0.015, 0.02, 0.97, 0.36]); ax.set_xlim(0, 100); ax.set_ylim(0, 30); ax.axis("off")
    ax.text(50, 29.5, T["c"], ha="center", va="top", fontsize=12, fontweight="bold")
    xs = [(2, 19), (21.5, 38.5), (41, 59), (61.5, 79), (81.5, 98)]
    texts = [T["cal"], T["fm"], T["inv"], T["post"], T["outs"]]
    styles = [GREEN, BLUE, BLUE, BLUE, ORANGE]
    for (a, b), t, (fc, ec) in zip(xs, texts, styles):
        box(ax, a, 8, b, 25, t, fc, ec, fs=8.3)
    for i in range(4):
        arr(ax, (xs[i][1], 16.5), (xs[i + 1][0], 16.5), color="#555555", ms=10)
    box(ax, 41, 0.8, 79, 6.2, T["hyb"], *GOLD, fs=7.8, dashed=True)
    arr(ax, (60, 6.2), (50, 8), color="#BF9000", ls=(0, (3, 2)), ms=8)
    ax.text(2, 4.2, T["met"], ha="left", va="center", fontsize=7.8, color="#333333")

    name = "Fig1_概念图_ZH.png" if zh else "Fig1_概念图_EN.png"
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, name.replace(".png", ".pdf")), bbox_inches="tight", facecolor="white")
    plt.close(fig)

# ----------------------------------------------------------------------------
# Fig.7 算法流程图
# ----------------------------------------------------------------------------
def make_flow(lang):
    setup(lang)
    zh = lang == "zh"
    T = dict(
        inp=("Input: 7-channel grayscale images $I_1$–$I_7$\nCH1 459 nm … CH7 624 nm · 12-bit · 960×960\nfile names carry channel index" if not zh
             else "输入：7 通道灰度图 $I_1$–$I_7$\nCH1 459 nm … CH7 624 nm · 12-bit · 960×960\n文件名带通道序号"),
        pre=("Pre-processing\n• whole-stack normalization\n• noise-floor subtraction\n• lateral chromatic registration\n  (display/fusion only, not for focus measure)" if not zh
             else "预处理\n• 整栈统一归一化\n• 扣除噪声底\n• 横向色差配准（仅用于融合/显示）"),
        fm=("Focus feature extraction\n• band-pass energy per channel\n• 7-D focus vector $F=[f_1,\\ldots,f_7]$\n• axial kernel truncated at $\\sigma$ = 24 px" if not zh
            else "焦点特征提取\n• 逐通道带通能量\n• 7 维焦点向量 $F=[f_1,\\ldots,f_7]$\n• 轴向核在 $\\sigma$ = 24 px 截断"),
        inv=("Depth inversion\n• 7-D PSF template matching (Hellinger least squares)\n• parabolic sub-pixel interpolation\n• confidence = second-best-valley margin\n• optional: active–passive hybrid via\n  micro-grid dual-pass $|OTF|^2$ gating" if not zh
             else "深度反演\n• 7 维 PSF 模板匹配（Hellinger 最小二乘拟合）\n• 抛物线亚像素插值\n• 置信度 = 次优谷裕度\n• 可选：共轭微网格双程 $|OTF|^2$ 选通\n  实现主被动混合测深"),
        post=("Post-processing\n• median outlier removal\n• harmonic membrane inpainting\n• EDOF weights $\\propto$ focus-energy$^2$ (2× guided filter)\n• step-preserving guided filtering" if not zh
              else "后处理\n• 中值去孤立点\n• 调和膜插值\n• EDOF 权重 $\\propto$ 焦点能量$^2$（两次引导滤波）\n• 台阶保护引导滤波"),
        out=("Outputs\nEDOF image · depth map (float32, µm)\nconfidence map · valid mask\ntrue color (CIE 1931) · 3D point cloud (.ply)" if not zh
             else "输出\nEDOF 图像 · 深度图（float32，µm）\n置信度图 · 有效掩膜\n真彩（CIE 1931）· 三维点云（.ply）"),
        cal=("Calibration file (.ccal)\nfive-step physical calibration\n• axial $z(\\lambda)$ focal curve\n• lateral chromatic (~3%)\n• per-channel intensity\n• defocus PSF / kernel\n• noise floor" if not zh
             else "标定文件 (.ccal)\n五步物理标定\n• 轴向 $z(\\lambda)$ 焦面曲线\n• 横向色差（约 3%）\n• 逐通道光强\n• 离焦 PSF / 核\n• 噪声底"),
        acq=("Acquisition\n7 frames in ≤ 0.2 s (5–6 Hz)\nsoftware sequential switching\nrolling shutter · first-frame discard\nno hardware trigger" if not zh
             else "采集\n7 帧 ≤ 0.2 s（5–6 Hz）\n软件顺序切灯\n卷帘快门 · 首帧丢弃\n无需硬件触发"),
        val=("Validation (synthetic CCCID, 8 FOV)\nMAE 6.32 → 3.39 µm\nbad (>10 µm) 21.6% → 2.0%\nEDOF sharpness 0.0047 → 0.0058\n960²: 1.7 s → 4.4 s (v1 → v2)" if not zh
             else "验证（合成 CCCID，8 个视场）\nMAE 6.32 → 3.39 µm\nbad（>10 µm）21.6% → 2.0%\nEDOF 锐度 0.0047 → 0.0058\n960²：1.7 s → 4.4 s（v1 → v2）"),
        leg=("blue = processing · green = calibration / physics · gold = optional module · orange = outputs" if not zh
             else "蓝色 = 处理步骤 · 绿色 = 标定/物理 · 金色 = 可选模块 · 橙色 = 输出"),
        hyb=("Active–passive hybrid (optional)\nconjugate 45° micro-grid at\nillumination-branch conjugate plane\ndual-pass $|OTF|^2$ gating" if not zh
             else "主被动混合（可选）\n照明支管样品共轭面置 45° 微网格\n双程 $|OTF|^2$ 选通"),
    )
    fig = plt.figure(figsize=(14.5, 11.2), dpi=200)
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98]); ax.set_xlim(0, 120); ax.set_ylim(0, 122); ax.axis("off")

    cx0, cx1 = 40, 84
    boxes = [
        (T["inp"], 106, 119, GREY, 9.4),
        (T["pre"], 86, 102, BLUE, 9.4),
        (T["fm"], 68, 82, BLUE, 9.4),
        (T["inv"], 38, 64, BLUE, 9.4),
        (T["post"], 18, 34, BLUE, 9.4),
        (T["out"], 2, 14, ORANGE, 9.2),
    ]
    for t, y0, y1, (fc, ec), fs in boxes:
        box(ax, cx0, y0, cx1, y1, t, fc, ec, fs=fs)
    arr(ax, (62, 106), (62, 102)); arr(ax, (62, 86), (62, 82))
    arr(ax, (62, 68), (62, 64)); arr(ax, (62, 38), (62, 34)); arr(ax, (62, 18), (62, 14))

    # left: calibration
    box(ax, 2, 36, 34, 68, T["cal"], *GREEN, fs=8.8)
    arr(ax, (34, 58), (40, 58), color="#548235")
    box(ax, 2, 74, 34, 92, T["hyb"], *GOLD, fs=8.2, dashed=True)
    arr(ax, (34, 82), (40, 60), color="#BF9000", ls=(0, (3, 2)), ms=8)

    # right: acquisition & validation
    box(ax, 94, 96, 118, 116, T["acq"], *GREEN, fs=8.6)
    arr(ax, (94, 108), (84, 112), color="#548235", ms=8)
    box(ax, 94, 18, 118, 36, T["val"], *GREY, fs=8.2)
    arr(ax, (94, 27), (84, 27), color="#595959", ls=(0, (3, 2)), ms=8)
    ax.text(2, 0.5, T["leg"], fontsize=7.4, color="#666666", va="bottom")

    name = "Fig7_算法流程_ZH.png" if zh else "Fig7_算法流程_EN.png"
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, name.replace(".png", ".pdf")), bbox_inches="tight", facecolor="white")
    plt.close(fig)

for lg in ("en", "zh"):
    make_concept(lg)
    make_flow(lg)
print("done:", os.listdir(OUT))
