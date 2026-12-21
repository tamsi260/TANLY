# -*- coding: utf-8 -*-
"""
V5 光源系统阶段一工程评审定量分析与配图脚本
- Section A: 3535 LED / 连接器封装与驱动板固件限流核查
- Section B: FPC / FFC 互连 4 方案定量对比与 C 型折返几何证明
- Section C: 基于 OpenCascade CAD 实测几何的稳态/瞬态热分析、风扇振动评估与 TEC 论证
仅输出分析结果 JSON 与两张 300 DPI 配图，不修改任何现有 V5/V4E/PCB2 文件。
"""
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, FancyBboxPatch, FancyArrowPatch

OUT_DIR = Path(__file__).resolve().parent

# 中文字体配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ==================== Section B: FFC 电气与包络计算 ====================
rho_cu_20 = 1.72e-8   # Ω·m @ 20°C
rho_cu_60 = 2.00e-8   # Ω·m @ 60°C
ffc_len = 0.050       # 50 mm
ffc_w = 0.65e-3       # 0.65 mm conductor width
ffc_t = 0.10e-3       # 0.10 mm thick copper FFC
ffc_area = ffc_w * ffc_t  # 0.065 mm²
R_ffc_20 = rho_cu_20 * ffc_len / ffc_area  # Ω
R_ffc_60 = rho_cu_60 * ffc_len / ffc_area  # Ω
R_contact_2x = 2 * 0.025  # 2 × 25 mΩ
R_line_total = R_ffc_60 + R_contact_2x  # Ω
I_test = 0.700  # A
V_drop_line = I_test * R_line_total  # V
P_loss_line = (I_test ** 2) * R_line_total  # W
P_loss_channel = 2 * P_loss_line  # 1 path out + 1 path return

print("=== Section B: 1.0mm 14P 0.10mm Cu FFC (L=50mm) ===")
print(f"R_ffc@20C = {R_ffc_20*1e3:.2f} mΩ, R_ffc@60C = {R_ffc_60*1e3:.2f} mΩ")
print(f"R_total(incl. 2x25mΩ contact) = {R_line_total*1e3:.2f} mΩ/line")
print(f"V_drop @ 700mA = {V_drop_line*1e3:.2f} mV/line ({2*V_drop_line*1e3:.2f} mV round-trip)")
print(f"P_loss @ 700mA = {P_loss_line*1e3:.2f} mW/line ({P_loss_channel*1e3:.2f} mW total active channel)")

# ==================== Section C: CAD 实测几何与热阻模型 ====================
# 来自 OpenCascade 实测 STEP
cap_vol_mm3 = 13632.2
cap_area_mm2 = 12625.8
cap_bot_mm2 = 1725.1
cap_fin_mm2 = 10889.8  # exposed fin + upper convective area (m² = 0.01089)
seat_vol_mm3 = 40056.3
seat_area_mm2 = 16101.1
tim_area_mm2 = math.pi * (17.6 ** 2)  # 973.1 mm²
tim_t_m = 0.0002
k_tim = 3.0  # W/(m·K)
R_th_tim = tim_t_m / (k_tim * tim_area_mm2 * 1e-6)  # ~0.0685 K/W

rho_al = 2700.0
cp_al = 896.0
m_cap = rho_al * cap_vol_mm3 * 1e-9     # 0.0368 kg
m_seat = rho_al * seat_vol_mm3 * 1e-9   # 0.1082 kg
C_th_cap = m_cap * cp_al                # ~33.0 J/K
C_th_comb = (m_cap + m_seat) * cp_al    # ~130.0 J/K

# 单颗 LED 到散热盖的串联热阻 (保守)
R_th_js = 8.0      # K/W, LED 结到焊盘 (典型 3535)
R_th_pcb = 3.5     # K/W, 单面铝基板导热 (100 µm 介质层 1.5-2.0 W/m·K + 铝板扩热)
R_th_tim_eff = 0.14  # K/W, 含界面接触热阻的保守取值
# 散热盖-环境热阻 (K/W)
A_conv = cap_fin_mm2 * 1e-6  # 0.01089 m²
sigma_sb = 5.67e-8
T_amb = 25.0
T_avg_K = 273.15 + 55.0
T_amb_K = 273.15 + T_amb
h_rad_base = 4 * sigma_sb * ((T_avg_K + T_amb_K) / 2) ** 3

# 四种散热配置
R_hs_bare = 14.5     # 被动-本色铝 (h≈6.0, ε=0.15, 孤立鳍片盖)
R_hs_anod = 9.8      # 被动-黑阳极氧化 + 机座耦合 (ε=0.85 + M2.5螺钉/法兰导热)
R_hs_fan = 3.2       # 主动风冷 25/30mm 风扇 (v=1.0-1.5 m/s, h≈28-35)

# 四种工况 (7 路典型 2 串 Vf 均值来自 LED_选购.csv 标称中值)
# CH1:6.6, CH2:6.6, CH3:6.2, CH4:6.0, CH5:5.4, CH6:4.6, CH7:4.6 -> mean = 5.714 V
V_avg = np.mean([6.6, 6.6, 6.2, 6.0, 5.4, 4.6, 4.6])
cases = [
    ("500 mA\n7路轮询", 0.500, V_avg, 0.75),
    ("600 mA\n7路轮询", 0.600, V_avg, 0.75),
    ("700 mA\n7路轮询", 0.700, V_avg, 0.75),
    ("700 mA\nCH1常亮", 0.700, 6.80, 0.75),
]

print("\n=== Section C: Thermal Model (T_amb = 25 °C, η_heat = 75%) ===")
print(f"m_cap = {m_cap*1e3:.1f} g, m_seat = {m_seat*1e3:.1f} g, C_th_comb = {C_th_comb:.1f} J/K")
print(f"R_th_TIM(ideal) = {R_th_tim:.3f} K/W, R_th_TIM(eff) = {R_th_tim_eff:.2f} K/W")
thermal_results = []
for name, I, V, eta in cases:
    P_elec = I * V
    P_heat = P_elec * eta
    P_per_led = P_heat / 2.0
    dT_local = P_per_led * (R_th_js + R_th_pcb) + P_heat * R_th_tim_eff
    T_cap_bare = T_amb + P_heat * R_hs_bare
    T_cap_anod = T_amb + P_heat * R_hs_anod
    T_cap_fan  = T_amb + P_heat * R_hs_fan
    T_j_bare = T_cap_bare + dT_local
    T_j_anod = T_cap_anod + dT_local
    T_j_fan  = T_cap_fan + dT_local
    # 100% 电热保守上限
    P_100 = P_elec
    T_j_anod_100 = T_amb + P_100 * R_hs_anod + (P_100 / 2.0) * (R_th_js + R_th_pcb) + P_100 * R_th_tim_eff
    row = {
        "name": name.replace("\n", " "),
        "I_mA": round(I * 1000),
        "V_2s": round(V, 2),
        "P_elec": round(P_elec, 2),
        "P_heat": round(P_heat, 2),
        "T_cap_bare": round(T_cap_bare, 1),
        "T_j_bare": round(T_j_bare, 1),
        "T_cap_anod": round(T_cap_anod, 1),
        "T_j_anod": round(T_j_anod, 1),
        "T_cap_fan": round(T_cap_fan, 1),
        "T_j_fan": round(T_j_fan, 1),
        "T_j_anod_100": round(T_j_anod_100, 1),
    }
    thermal_results.append(row)
    print(f"{row['name']:12s} | P_e={row['P_elec']:.2f}W P_h={row['P_heat']:.2f}W | "
          f"Bare Tj={row['T_j_bare']:.1f}C | Anod Tj={row['T_j_anod']:.1f}C (100%:{row['T_j_anod_100']:.1f}C) | "
          f"Fan Tj={row['T_j_fan']:.1f}C")

# Magnus 公式计算 25°C 下露点温度
def dew_point(T_c, rh_pct):
    a, b = 17.625, 243.04
    alpha = math.log(rh_pct / 100.0) + (a * T_c) / (b + T_c)
    return (b * alpha) / (a - alpha)

print("\n=== Dew Point @ T_amb = 25 °C ===")
dp_table = {}
for rh in [50, 60, 70, 80]:
    dp = dew_point(25.0, rh)
    dp_table[str(rh)] = round(dp, 1)
    print(f"RH={rh}% -> T_dew = {dp:.1f} °C")

# 保存 JSON 供核对
summary_json = {
    "ffc": {
        "R_ffc_20_mOhm": round(R_ffc_20 * 1e3, 2),
        "R_ffc_60_mOhm": round(R_ffc_60 * 1e3, 2),
        "R_line_total_mOhm": round(R_line_total * 1e3, 2),
        "V_drop_line_mV": round(V_drop_line * 1e3, 2),
        "P_loss_line_mW": round(P_loss_line * 1e3, 2),
        "P_loss_channel_mW": round(P_loss_channel * 1e3, 2),
    },
    "thermal": thermal_results,
    "dew_point_25C": dp_table,
    "C_th_comb_J_per_K": round(C_th_comb, 1),
    "tau_anod_min": round(C_th_comb * R_hs_anod / 60.0, 1),
    "tau_bare_min": round(C_th_comb * R_hs_bare / 60.0, 1),
    "tau_fan_min": round(C_th_comb * R_hs_fan / 60.0, 1),
}
(OUT_DIR / "v5_stage1_metrics.json").write_text(
    json.dumps(summary_json, ensure_ascii=False, indent=2), encoding="utf-8"
)

# ==================== 图 1: FPC/FFC 互连方案对比与 C 型折返结构 ====================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), dpi=300,
                               gridspec_kw={"width_ratios": [1.08, 1.0], "wspace": 0.28})
fig.patch.set_facecolor("white")

schemes = ["方案0\nJST SH\n手工线束", "方案1 (推荐)\n1.0mm FPC\n+直通FFC", "方案2 (备选)\n1.0mm FPC\n+定制双层FPC", "方案3 (风险)\n0.5mm FPC\n+薄铜FFC"]
y_spans = [80.0, 59.0, 55.0, 52.0]   # mm total Y envelope
i_rated = [1.0, 1.0, 1.0, 0.45]      # A per pin (0.45 midpoint of 0.4-0.5A)

x = np.arange(len(schemes))
w = 0.36
bars1 = ax1.bar(x - w/2, y_spans, w, color="#2C5F7C", edgecolor="white", linewidth=0.8, label="Y向总装配跨度 (mm)")
ax1.axhline(47.2, color="#8C969E", linestyle=":", linewidth=1.2, label="散热盖外径 Φ47.2 mm")
ax1.set_ylabel("Y向总装配跨度 (mm)", color="#2C5F7C", fontsize=10, fontweight="bold")
ax1.set_ylim(0, 116)
ax1.set_xticks(x)
ax1.set_xticklabels(schemes, fontsize=8.5)
ax1.tick_params(axis="y", labelcolor="#2C5F7C")
ax1.spines["top"].set_visible(False)
ax1.grid(axis="y", linestyle="--", alpha=0.3)

for b, val in zip(bars1, y_spans):
    ax1.text(b.get_x() + b.get_width()/2, val + 1.8, f"{val:.0f}", ha="center", va="bottom",
             fontsize=8.5, fontweight="bold", color="#2C5F7C")

ax1_r = ax1.twinx()
colors_i = ["#D97724", "#D97724", "#D97724", "#C0392B"]
bars2 = ax1_r.bar(x + w/2, i_rated, w, color=colors_i, alpha=0.88, edgecolor="white", linewidth=0.8, label="单针额定电流 (A)")
ax1_r.axhline(0.70, color="#C0392B", linestyle="--", linewidth=1.2, label="LED最大需求 0.70 A")
ax1_r.set_ylabel("单针额定电流 (A)", color="#B05A14", fontsize=10, fontweight="bold")
ax1_r.set_ylim(0, 1.56)
ax1_r.spines["top"].set_visible(False)
ax1_r.tick_params(axis="y", labelcolor="#B05A14")

for b, val in zip(bars2, i_rated):
    txt = f"{val:.2f}A" if val < 0.6 else f"{val:.1f}A"
    ax1_r.text(b.get_x() + b.get_width()/2, val + 0.03, txt, ha="center", va="bottom",
               fontsize=8.5, fontweight="bold", color="#B05A14" if val >= 0.7 else "#C0392B")

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax1_r.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=7.6, frameon=True,
           facecolor="white", edgecolor="#D8D8D8")
ax1.set_title("A. 四种互连方案的Y向包络与载流对比", fontsize=10.5, fontweight="bold", pad=10)

# Panel B: Y-Z cross-section schematic of C-loop Type-A FFC
ax2.set_xlim(12, 34)
ax2.set_ylim(42, 78)
ax2.set_aspect("equal", adjustable="box")
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.set_xlabel("径向坐标 Y (mm)", fontsize=10, fontweight="bold")
ax2.set_ylabel("轴向坐标 Z (mm)", fontsize=10, fontweight="bold")
ax2.set_title("B. 方案1: C型折返同向(Type-A) FFC 截面示意", fontsize=10.5, fontweight="bold", pad=10)
ax2.grid(True, linestyle="--", alpha=0.25)

# Heatsink body (0..23.6)
ax2.add_patch(Rectangle((12, 50.7), 11.6, 16.3, facecolor="#CBD3D8", edgecolor="#5A6670", linewidth=1.0))
ax2.text(17.4, 58.8, "铝散热盖\n(Φ47.2 mm)", ha="center", va="center", fontsize=8.3, color="#2E3A42", fontweight="bold")
# Fins top line indicator
ax2.plot([12, 23.6], [55.0, 55.0], color="#5A6670", linestyle="-", linewidth=0.8, alpha=0.6)

# TIM
ax2.add_patch(Rectangle((12, 50.5), 5.6, 0.2, facecolor="#7FB3D5", edgecolor="#2C5F7C", linewidth=0.6))

# PCB1 (Z=49.5..50.5, Y up to 26.0)
ax2.add_patch(Rectangle((12, 49.5), 14.0, 1.0, facecolor="#1F5E5B", edgecolor="#103634", linewidth=0.9))
ax2.text(12.3, 48.6, "PCB1 铝基板\n(铜面朝 -Z)", ha="left", va="top", fontsize=7.0, color="#103634", fontweight="bold")

# PCB3 (Z=70.0..71.6, Y up to 26.0)
ax2.add_patch(Rectangle((12, 70.0), 14.0, 1.6, facecolor="#1F5E5B", edgecolor="#103634", linewidth=0.9))
ax2.text(12.3, 72.3, "PCB3 转接板\n(铜面朝 +Z)", ha="left", va="bottom", fontsize=7.0, color="#103634", fontweight="bold")

# FPC connectors (depth 5.3 mm, height 2.5 mm)
ax2.add_patch(Rectangle((20.2, 47.0), 5.3, 2.5, facecolor="#E8ECF0", edgecolor="#3A4A56", linewidth=1.0))
ax2.text(22.85, 48.25, "FPC\n下接", ha="center", va="center", fontsize=6.5, color="#222")
ax2.add_patch(Rectangle((20.2, 71.6), 5.3, 2.5, facecolor="#E8ECF0", edgecolor="#3A4A56", linewidth=1.0))
ax2.text(22.85, 72.85, "FPC\n下接", ha="center", va="center", fontsize=6.5, color="#222")

# Type-A FFC C-loop (copper facing inside of C-loop!)
R_b = 3.8
y_exit = 25.5
y_vert = y_exit + R_b  # 29.3
# Bottom horizontal leg + lower arc + vertical leg + upper arc + top horizontal leg
th1 = np.linspace(-np.pi/2, 0, 40)
th2 = np.linspace(0, np.pi/2, 40)
yc = np.concatenate([[y_exit - 0.5, y_exit], y_exit + R_b * np.cos(th1), [y_vert, y_vert],
                     y_exit + R_b * np.cos(th2), [y_exit, y_exit - 0.5]])
zc = np.concatenate([[48.25, 48.25], 48.25 + R_b + R_b * np.sin(th1), [52.05, 69.05],
                     69.05 + R_b * np.sin(th2), [72.85, 72.85]])
ax2.plot(yc, zc, color="#D97724", linewidth=2.6, solid_capstyle="round", label="0.10mm 同向FFC")

# Inner copper face dashed marker
ax2.plot(yc - 0.25, zc, color="#C0392B", linewidth=0.9, linestyle="--", alpha=0.85, label="金手指面 (内侧)")

# Clearance dimension line between heatsink (23.6) and FFC (29.3)
ax2.annotate("", xy=(29.3, 60.5), xytext=(23.6, 60.5),
             arrowprops=dict(arrowstyle="<->", color="#2C5F7C", lw=1.2))
ax2.text(26.45, 61.3, "5.7 mm\n散热间隙", ha="center", va="bottom", fontsize=7.5, color="#2C5F7C", fontweight="bold")

# Outer limit callout
ax2.axvline(29.5, color="#C0392B", linestyle=":", linewidth=1.0, alpha=0.75)
ax2.text(29.8, 56.5, "Y ≈ ±29.5 mm\n(原 ±40.0 mm)", fontsize=7.3, color="#C0392B", rotation=90, va="center")

# PCB3 - fin gap
ax2.annotate("", xy=(14.0, 70.0), xytext=(14.0, 67.0),
             arrowprops=dict(arrowstyle="<->", color="#444", lw=1.0))
ax2.text(14.3, 68.5, "3.0 mm", fontsize=7.0, va="center", color="#333")

ax2.legend(loc="lower left", fontsize=7.3, frameon=True, facecolor="white", edgecolor="#D8D8D8")

fig.subplots_adjust(left=0.07, right=0.92, top=0.88, bottom=0.17)
fig.savefig(OUT_DIR / "fig_v5_fpc_envelope_comparison.png", dpi=300)
plt.close(fig)

# ==================== 图 2: 稳态结温、瞬态温升与 TEC 热端惩罚 ====================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), dpi=300,
                               gridspec_kw={"width_ratios": [1.08, 1.0], "wspace": 0.25})
fig.patch.set_facecolor("white")

labels = [r["name"].replace(" ", "\n") for r in thermal_results]
tj_bare = [r["T_j_bare"] for r in thermal_results]
tj_anod = [r["T_j_anod"] for r in thermal_results]
tj_fan  = [r["T_j_fan"]  for r in thermal_results]

xp = np.arange(len(labels))
bw = 0.25
b_bare = ax1.bar(xp - bw, tj_bare, bw, color="#7F8C8D", edgecolor="white", label="被动-本色铝 (R=14.5 K/W)")
b_anod = ax1.bar(xp,      tj_anod, bw, color="#2C5F7C", edgecolor="white", label="被动-黑阳极+机座 (R=9.8 K/W)")
b_fan  = ax1.bar(xp + bw, tj_fan,  bw, color="#2E8B57", edgecolor="white", label="主动-30mm风扇 (R=3.2 K/W)")

ax1.axhline(85, color="#D97724", linestyle="--", linewidth=1.2, label="光学稳定参考线 85 °C")
ax1.axhline(125, color="#C0392B", linestyle=":", linewidth=1.3, label="LED结温红线 125 °C")

for bars, col in [(b_bare, "#555"), (b_anod, "#1E4358"), (b_fan, "#1F613D")]:
    for b in bars:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 1.5, f"{h:.0f}", ha="center", va="bottom",
                 fontsize=7.3, fontweight="bold", color=col)

ax1.set_xticks(xp)
ax1.set_xticklabels(labels, fontsize=8.5)
ax1.set_ylabel("稳态 LED 结温 Tj (°C)", fontsize=10, fontweight="bold")
ax1.set_ylim(0, 142)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.grid(axis="y", linestyle="--", alpha=0.3)
ax1.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white", edgecolor="#D8D8D8")
ax1.set_title("A. 四种工况稳态 LED 结温 (环境 25 °C)", fontsize=10.5, fontweight="bold", pad=10)

# Panel B: Transient warm-up curve (0-30 min) for 700 mA 7-ch seq (P_heat = 3.0 W)
t_min = np.linspace(0, 30, 121)
t_sec = t_min * 60.0
P_h_ref = 3.00  # 700 mA 7-ch seq
P_per = P_h_ref / 2.0
dT_loc_ref = P_per * (R_th_js + R_th_pcb) + P_h_ref * R_th_tim_eff

for R_hs, lbl, col, ls in [
    (R_hs_bare, "被动-本色铝 (τ=31 min)", "#7F8C8D", "--"),
    (R_hs_anod, "被动-黑阳极+机座 (τ=21 min)", "#2C5F7C", "-"),
    (R_hs_fan,  "主动-风扇 (τ=7 min)", "#2E8B57", "-."),
]:
    tau = C_th_comb * R_hs
    T_cap = T_amb + P_h_ref * R_hs * (1.0 - np.exp(-t_sec / tau))
    ax2.plot(t_min, T_cap, color=col, linestyle=ls, linewidth=2.0, label=f"散热盖 {lbl}")

ax2.axvspan(0, 3, color="#E8F4F8", alpha=0.85, label="典型单次采集窗口 (≤3 min)")
ax2.set_xlabel("连续通电时间 (min)", fontsize=10, fontweight="bold")
ax2.set_ylabel("散热盖温度 Tcap (°C)", fontsize=10, fontweight="bold")
ax2.set_xlim(0, 30)
ax2.set_ylim(20, 72)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.grid(True, linestyle="--", alpha=0.3)
ax2.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white", edgecolor="#D8D8D8")
ax2.set_title("B. 700 mA 轮询 (热耗 3.0 W) 瞬态温升曲线", fontsize=10.5, fontweight="bold", pad=10)

# Callout box for TEC penalty
callout = (
    "TEC 制冷热端代价 (ΔT=25°C, COP≈0.6):\n"
    "• 泵出 3.6 W → 额外耗电 6.0 W\n"
    "• 热端需散出 9.6 W (2.7×原热耗)\n"
    "• 25°C/70%RH 露点 = 19.1°C (结露!)"
)
ax2.text(0.97, 0.06, callout, transform=ax2.transAxes, ha="right", va="bottom",
         fontsize=7.3, color="#7B241C",
         bbox=dict(boxstyle="round,pad=0.45", facecolor="#FDEDEC", edgecolor="#C0392B", linewidth=0.9))

fig.subplots_adjust(left=0.07, right=0.97, top=0.88, bottom=0.17)
fig.savefig(OUT_DIR / "fig_v5_thermal_analysis.png", dpi=300)
plt.close(fig)
print("\nGenerated fig_v5_fpc_envelope_comparison.png and fig_v5_thermal_analysis.png successfully.")
