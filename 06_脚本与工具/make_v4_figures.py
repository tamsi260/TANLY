# -*- coding: utf-8 -*-
"""make_v4_figures.py — 生成 V4 技术方案专属定量对比图，并复制既有已验证配图到 01_技术方案_V4/配图/。"""
import os
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

OUT_DIR = r"E:\比赛\挑战杯\01_技术方案_V4\配图"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. 中文字体设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 2. 生成 fig_v4_lightsource_evolution.png (双子图出版级对比图)
labels = [
    "旧双环-内环\n(R=2.35 mm)",
    "旧双环-外环\n(R=5.65 mm)",
    "V4A 单环样机\n(R=9.2 mm)",
    "V4E 单面铝基\n(R=16.2 mm)",
    "V4 推荐紧凑单环\nFR-4 (R=7.2 mm)*",
]

# 数据来源: 光线估算_无扩散片.csv / 喉口估算.csv (0.95 PTFE / 0.78 白油基准) 及实拍评审估算区间
total_eff = np.array([40.41, 35.31, 13.39, 7.13, 25.0])       # %
direct_eff = np.array([13.08, 7.00, 2.19, 0.87, 1.8])        # %
# V4 推荐方案区间误差棒 (22%–28%)
yerr_low = [0, 0, 0, 0, 3.0]
yerr_high = [0, 0, 0, 0, 3.0]

# Panel B: 原生 1920x1080 漫反射样品最暗通道单帧曝光 (ms) 与 7 帧总耗时 (s)
# 基准来自 001 漫反射实拍旧板 CH3 = 47.9 ms，按到孔光效折算
exp_labels = [
    "旧双环外环\n(001 实拍基准)",
    "V4A 单环\n(折算)",
    "V4E 单面铝基\n(折算 5.5× 损耗)",
    "V4 推荐紧凑单环\n(估算 1.4× 损耗)",
]
single_exp_ms = np.array([47.9, 126.0, 355.0, 68.0])
total_7f_s = single_exp_ms * 7.0 / 1000.0
# V4E 区间 260–450 ms -> 1.82–3.15 s (评审述约 2.0–3.5 s)
exp_err_low = [0, 0, 95.0, 10.0]
exp_err_high = [0, 0, 95.0, 10.0]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.0), dpi=300)
fig.patch.set_facecolor("white")

# --- Panel A: 到孔效率与直通光占比 ---
x = np.arange(len(labels))
w = 0.36
bars1 = ax1.bar(
    x - w / 2, total_eff, width=w, color="#1F3864", edgecolor="#1F3864",
    linewidth=0.6, label="总到孔效率 (%)", zorder=3
)
ax1.errorbar(
    [x[-1] - w / 2], [total_eff[-1]],
    yerr=[[yerr_low[-1]], [yerr_high[-1]]],
    fmt="none", ecolor="#B08A3E", elinewidth=1.6, capsize=4, zorder=4
)
bars2 = ax1.bar(
    x + w / 2, direct_eff, width=w, color="#6C8EBF", edgecolor="#4A6B99",
    linewidth=0.6, label="直达占发射比 (%)", zorder=3
)

for b, val in zip(bars1, total_eff):
    txt = f"~{val:.0f}%" if val == 25.0 else f"{val:.1f}%"
    ax1.text(b.get_x() + b.get_width() / 2, val + (3.6 if val == 25.0 else 1.0),
             txt, ha="center", va="bottom", fontsize=7.8, color="#1F3864", fontweight="bold")
for b, val in zip(bars2, direct_eff):
    txt = f"<{2.0:.0f}%" if val == 1.8 else f"{val:.1f}%"
    ax1.text(b.get_x() + b.get_width() / 2, val + 0.8,
             txt, ha="center", va="bottom", fontsize=7.6, color="#3B5B8C")

ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=8.0)
ax1.set_ylabel("占比 (%)", fontsize=9.5, color="#222222")
ax1.set_ylim(0, 50)
ax1.set_title("(a) 不同光源布局到孔效率与直通光对比\n(0.95 PTFE / 0.78 白油假设，100k 朗伯射线)", fontsize=10.2, fontweight="bold", color="#1F3864", pad=10)
ax1.grid(axis="y", linestyle="--", linewidth=0.5, color="#D0D7DE", zorder=0)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#D0D7DE", fontsize=8.2)

# --- Panel B: 漫反射样品曝光与 7 帧总耗时 ---
x2 = np.arange(len(exp_labels))
colors_b = ["#4A6B99", "#7B8D9E", "#B84A39", "#2E7D5B"]
bars_b = ax2.bar(x2, total_7f_s, width=0.52, color=colors_b, edgecolor="#333333", linewidth=0.5, zorder=3)
ax2.errorbar(
    [x2[2], x2[3]], [total_7f_s[2], total_7f_s[3]],
    yerr=[[exp_err_low[2] * 7 / 1000.0, exp_err_low[3] * 7 / 1000.0],
          [exp_err_high[2] * 7 / 1000.0, exp_err_high[3] * 7 / 1000.0]],
    fmt="none", ecolor="#222222", elinewidth=1.4, capsize=4, zorder=4
)

# 0.2 s 目标红线
ax2.axhline(0.20, color="#C0392B", linestyle="--", linewidth=1.4, zorder=4)
ax2.text(3.38, 0.25, "系统目标线 ≤ 0.20 s", ha="right", va="bottom",
         fontsize=8.0, color="#C0392B", fontweight="bold")

for b, val, ms in zip(bars_b, total_7f_s, single_exp_ms):
    offset = 0.72 if ms == 355.0 else 0.14
    ax2.text(b.get_x() + b.get_width() / 2, val + offset,
             f"{val:.2f} s\n({ms:.0f} ms/帧)", ha="center", va="bottom",
             fontsize=7.8, color="#222222", fontweight="bold")

ax2.set_xticks(x2)
ax2.set_xticklabels(exp_labels, fontsize=8.0)
ax2.set_ylabel("7 帧采集总耗时 (s)", fontsize=9.5, color="#222222")
ax2.set_ylim(0, 3.85)
ax2.set_title("(b) 漫反射样品 1920×1080 采集耗时估算\n(以 001 实拍 CH3 = 47.9 ms 为基准折算)", fontsize=10.2, fontweight="bold", color="#1F3864", pad=10)
ax2.grid(axis="y", linestyle="--", linewidth=0.5, color="#D0D7DE", zorder=0)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

fig.text(0.5, 0.01,
         "* 注：V4 推荐紧凑单环 (2020×14 颗, FR-4 双层白油 + 密集热过孔) 为实拍评审给出的目标设计区间，投产前仍需首件光功率与光谱复测确认。",
         ha="center", fontsize=7.6, color="#555555")

plt.tight_layout(rect=[0, 0.035, 1, 1])
out_fig = os.path.join(OUT_DIR, "fig_v4_lightsource_evolution.png")
plt.savefig(out_fig, dpi=300, facecolor="white")
plt.close()
print(f"Generated: {out_fig}")

# 3. 复制既有已验证配图到 V4 配图目录（源文件只读保留不动）
copies = [
    (r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_2_led_spectrum_analysis.png", "fig_v3_2_led_spectrum_analysis.png"),
    (r"E:\比赛\挑战杯\10_实拍与光谱测量数据\04_合成结果_1220\002_芯片键合球_6通道合成\summary_result.png", "002_芯片键合球_6通道合成_summary.png"),
    (r"E:\比赛\挑战杯\10_实拍与光谱测量数据\04_合成结果_1220\001_显微表面_4通道合成\summary_result.png", "001_显微表面_4通道合成_summary.png"),
    (r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\06_V4_单环防漏光样机\V4A_装配与剖切.png", "V4A_装配与剖切.png"),
    (r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\10_V4E_加宽VCOM与匀光片\V4E_装配与剖切.png", "V4E_装配与剖切.png"),
    (r"E:\比赛\挑战杯\04_比赛事务\专利申请\专利附图\图1_全剖面装配结构示意图_V2.png", "图1_全剖面装配结构示意图_V2.png"),
    (r"E:\比赛\挑战杯\04_比赛事务\专利申请\专利附图\图4_抱棒O型圈棱角接触与全内反射空气隙剖视图.png", "图4_抱棒O型圈棱角接触与全内反射空气隙剖视图.png"),
    (r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_1_optical_principle.png", "fig_v3_1_optical_principle.png"),
    (r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_1_feasibility_sim.png", "fig_v3_1_feasibility_sim.png"),
]

for src, dst_name in copies:
    dst = os.path.join(OUT_DIR, dst_name)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied: {dst_name}")
    else:
        print(f"MISSING SOURCE: {src}")

# 4. 验证全部 PNG 尺寸与完整性
print("\n=== Asset Verification ===")
for fn in sorted(os.listdir(OUT_DIR)):
    if fn.lower().endswith(".png"):
        p = os.path.join(OUT_DIR, fn)
        with Image.open(p) as im:
            print(f"  {fn}: {im.size[0]}x{im.size[1]} px, {os.path.getsize(p)/1024:.1f} KB")
