# -*- coding: utf-8 -*-
"""V3 报告配图: 七通道波段-深度映射 / 同轴光路链 / 整机系统拓扑."""
import math
from PIL import Image, ImageDraw, ImageFont

FB = r"C:\Windows\Fonts\msyhbd.ttc"
FR = r"C:\Windows\Fonts\msyh.ttc"
NAVY = (31, 56, 100)
BLUE = (46, 95, 163)
GREY = (90, 96, 105)
LGREY = (210, 214, 220)
BG = (255, 255, 255)


def f(sz, bold=False):
    return ImageFont.truetype(FB if bold else FR, sz)


def wave_rgb(lam):
    """450-650 nm -> RGB (近似可见光谱)."""
    if lam < 440:
        return (60, 60, 160)
    if lam < 490:
        t = (lam - 440) / 50
        return (int(40 + 40 * t), int(60 + 120 * t), 220)
    if lam < 510:
        t = (lam - 490) / 20
        return (int(40 + 40 * t), int(200 + 40 * t), int(220 - 40 * t))
    if lam < 580:
        t = (lam - 510) / 70
        return (int(60 + 180 * t), int(220 + 10 * t), int(60 - 40 * t))
    if lam < 645:
        t = (lam - 580) / 65
        return (255, int(200 - 170 * t), 30)
    return (220, 30, 30)


def txt(d, xy, s, sz=22, fill=(0, 0, 0), anchor="lm", bold=False):
    d.text(xy, s, font=f(sz, bold), fill=fill, anchor=anchor)


# ---------------------------------------------------------------------------
# 图 1: 七通道波段-深度映射
# ---------------------------------------------------------------------------
W, H = 1900, 820
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)

bands = [
    (1, 450, 469, 459, -129, -100, "455 nm 宝石蓝"),
    (2, 469, 489, 479, -100, -72, "475 nm 蓝"),
    (3, 489, 511, 500, -72, -43, "505 nm 青"),
    (4, 511, 537, 524, -43, -15, "525 nm 绿"),
    (5, 537, 566, 551, -15, 13, "PC-Lime 550"),
    (6, 566, 602, 583, 13, 42, "PC-Amber 585"),
    (7, 602, 650, 624, 42, 70, "615+635 nm 红"),
]

X0, X1 = 170, 1760
ZMIN, ZMAX = -135, 76


def px(z):
    return X0 + (z - ZMIN) * (X1 - X0) / (ZMAX - ZMIN)


txt(d, (60, 52), "七通道波段—深度映射", 34, NAVY, bold=True)
txt(d, (60, 100), "把物镜 199 µm 的色焦移等分为 7 段，每段约 28 µm；波段“蓝窄红宽”，首尾相接无空档",
    20, GREY)

# 顶部波长轴
Y_LAM = 190
d.line([X0, Y_LAM, X1, Y_LAM], fill=GREY, width=2)
for lam in range(450, 651, 20):
    # 用波段端点线性映射到 x(以 450-650 对应整幅)
    x = X0 + (lam - 450) * (X1 - X0) / 200.0
    d.line([x, Y_LAM, x, Y_LAM + 8], fill=GREY, width=2)
    txt(d, (x, Y_LAM - 18), str(lam), 16, GREY, anchor="mm")
txt(d, (60, Y_LAM - 18), "λ/nm", 18, GREY, anchor="lm")

# 7 段色带
Y_BAR, H_BAR = 250, 120
for i, (ch, l0, l1, lc, z0, z1, name) in enumerate(bands):
    xa, xb = px(z0), px(z1)
    col = wave_rgb(lc)
    d.rectangle([xa, Y_BAR, xb, Y_BAR + H_BAR], fill=col, outline=(255, 255, 255), width=3)
    # 通道号
    txt(d, ((xa + xb) / 2, Y_BAR + H_BAR / 2 - 16), "CH%d" % ch, 24, (255, 255, 255), "mm", True)
    txt(d, ((xa + xb) / 2, Y_BAR + H_BAR / 2 + 18), "%d nm" % lc, 20, (255, 255, 255), "mm", True)
    # 上方波长范围
    txt(d, ((xa + xb) / 2, Y_BAR - 18), "%d–%d" % (l0, l1), 16, GREY, "mm")
    # 下方深度范围
    txt(d, ((xa + xb) / 2, Y_BAR + H_BAR + 20), "%+d ~ %+d µm" % (z0, z1), 16, GREY, "mm")

# 深度轴
Y_AX = 470
d.line([X0, Y_AX, X1, Y_AX], fill=GREY, width=2)
for z in range(-120, 61, 20):
    x = px(z)
    d.line([x, Y_AX, x, Y_AX + 8], fill=GREY, width=2)
    txt(d, (x, Y_AX + 24), "%+d" % z, 16, GREY, "ma")
txt(d, (X1 + 20, Y_AX + 24), "z/µm", 18, GREY, "lm")

# 关键标注
Y_NOTE = 580
d.line([px(-129), Y_NOTE, px(70), Y_NOTE], fill=BLUE, width=3)
for z in (-129, 70):
    d.line([px(z), Y_NOTE - 10, px(z), Y_NOTE + 10], fill=BLUE, width=3)
txt(d, ((px(-129) + px(70)) / 2, Y_NOTE - 26), "总色焦移 199 µm", 22, BLUE, "mm", True)

# 右侧说明框
bx, by = 1500, 610
d.rectangle([bx, by, bx + 340, by + 150], outline=LGREY, width=2, fill=(248, 250, 253))
notes = ["带宽：19 → 48 nm", "深度：每段约 28 µm", "全段连续、无重叠"]
for i, s in enumerate(notes):
    txt(d, (bx + 18, by + 26 + i * 40), s, 19, GREY)

im.save(r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_bands.png", dpi=(220, 220))
print("saved fig_v3_bands.png")

# ---------------------------------------------------------------------------
# 图 2: 同轴光路链
# ---------------------------------------------------------------------------
W2, H2 = 1240, 1250
im2 = Image.new("RGB", (W2, H2), BG)
d2 = ImageDraw.Draw(im2)


def box(dr, xy, fill=(232, 238, 248), outline=BLUE, w=3, radius=8):
    dr.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=w)


def arrow(dr, p0, p1, color=NAVY, w=4, head=14):
    dr.line([p0, p1], fill=color, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (+1, -1):
        dr.line([p1, (p1[0] - head * math.cos(ang + s * 0.42),
                      p1[1] - head * math.sin(ang + s * 0.42))], fill=color, width=w)


txt(d2, (60, 46), "共轴落射光路链", 34, NAVY, bold=True)
txt(d2, (60, 96), "7 色 LED 经匀光棒混合后，从镜筒竖直折角支管 Φ8 mm 阶梯口进入 50:50 分束镜，与探测光共用同一物镜",
    18, GREY)

# 光轴
AX = 760
d2.line([AX, 1160, AX, 250], fill=(225, 228, 232), width=3)

# LED 阵列
box(d2, (90, 500, 300, 640), (255, 248, 225), (180, 140, 30))
for k, lam in enumerate([455, 475, 505, 525, 551, 585, 625]):
    cx = 115 + (k % 4) * 55
    cy = 530 + (k // 4) * 55
    d2.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=wave_rgb(lam), outline=(120, 90, 20))
txt(d2, (195, 665), "7 色 LED 阵列（Φ6 mm 内）", 18, GREY, "ma")

# 匀光棒
box(d2, (330, 545, 560, 595), (225, 242, 228), (40, 120, 70))
for k in range(9):
    d2.line([(340 + k * 24), 548, (340 + k * 24), 592], fill=(150, 190, 165), width=2)
txt(d2, (445, 665), "Φ8 匀光棒 + 毛玻璃", 18, GREY, "ma")

# 镜筒侧口
arrow(d2, (300, 570), (330, 570))
arrow(d2, (560, 570), (610, 570))

# 分束镜盒（镜筒）
box(d2, (610, 470, 910, 690), (235, 240, 250), NAVY, 3)
d2.line([640, 660, 880, 500], fill=NAVY, width=4)
txt(d2, (760, 585), "50:50 分束镜", 20, NAVY, "mm", True)
txt(d2, (760, 615), "（400–1500 nm 内置）", 15, GREY, "mm")
arrow(d2, (610, 570), (640, 570))
arrow(d2, (880, 500), (880, 430))

# 镜筒 + 相机（上方）
box(d2, (800, 330, 960, 430), (240, 242, 246), NAVY, 2)
txt(d2, (880, 368), "1× 同轴镜筒", 18, NAVY, "mm", True)
txt(d2, (880, 398), "总长 246.4 mm", 14, GREY, "mm")
box(d2, (790, 210, 970, 330), (228, 232, 238), (60, 66, 74), 3)
d2.rectangle([810, 225, 950, 295], fill=(70, 78, 96))
txt(d2, (880, 260), "G3M662M", 18, (255, 255, 255), "mm", True)
txt(d2, (985, 245), "标准 C 口 / 17.526 mm", 16, GREY)
txt(d2, (985, 272), "2.9 µm / 960×960 ROI", 15, GREY)
arrow(d2, (880, 430), (880, 330))

# 物镜（下方）
box(d2, (650, 690, 870, 820), (226, 236, 250), NAVY, 3)
for yy in (710, 750, 790):
    d2.ellipse([700, yy - 16, 820, yy + 16], outline=BLUE, width=3)
txt(d2, (800, 850), "色散物镜 19.6× / NA 0.44", 19, NAVY, "lm", True)
txt(d2, (800, 878), "M26×36T（附 RMS 转接）", 16, GREY, "lm")
arrow(d2, (760, 690), (760, 660))

# 样品
box(d2, (640, 950, 880, 980), (255, 246, 222), (170, 120, 20), 2)
txt(d2, (760, 1000), "样品（手动 XY / Z 台）", 19, GREY, "ma")
txt(d2, (760, 1030), "WD 1.783–1.982 mm，窗口 199 µm", 17, (150, 40, 40), "ma")
d2.line([760, 820, 760, 950], fill=NAVY, width=3)
d2.line([735, 870, 785, 870], fill=NAVY, width=2)

# 图例
txt(d2, (60, 1120), "橙褐箭头：照明光路（7 色分时）　　深蓝箭头：探测/成像光路", 17, GREY)

im2.save(r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_optics.png", dpi=(220, 220))
print("saved fig_v3_optics.png")

# ---------------------------------------------------------------------------
# 图 3: 整机系统拓扑
# ---------------------------------------------------------------------------
W3, H3 = 2300, 1500
im3 = Image.new("RGB", (W3, H3), BG)
d3 = ImageDraw.Draw(im3)


def box3(xy, fill=(232, 238, 248), outline=BLUE, w=3, r=10):
    d3.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=w)


def arrow3(p0, p1, color=NAVY, w=4, head=16):
    d3.line([p0, p1], fill=color, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (+1, -1):
        d3.line([p1, (p1[0] - head * math.cos(ang + s * 0.42),
                      p1[1] - head * math.sin(ang + s * 0.42))], fill=color, width=w)


def elbow3(pts, color=NAVY, w=4, head=16):
    for a, b in zip(pts[:-2], pts[1:-1]):
        d3.line([a, b], fill=color, width=w)
    arrow3(pts[-2], pts[-1], color, w, head)


txt(d3, (60, 46), "整机系统拓扑", 36, NAVY, bold=True)
txt(d3, (60, 100), "光机主链立式布置，成品 Z 轴与 X/Y 均无电动扫描；7 色分时照明由 STM32 恒流驱动，图像经 USB 3.0 送入笔记本电脑实时推理",
    20, GREY)

# 分区标题
txt(d3, (120, 160), "光机主链（Z 轴零运动）", 22, BLUE, bold=True)
txt(d3, (1640, 160), "电控 · 计算 · 显示", 22, BLUE, bold=True)

# 底板
box3((180, 1290, 1080, 1350), (238, 240, 244), (120, 126, 134), 3, 6)
txt(d3, (600, 1372), "300×300 mm 光学底板 + 高刚性立式立柱（≥400 mm）", 17, GREY, "ma")

# 立柱（右后方）
d3.rectangle([1010, 740, 1050, 1290], fill=(210, 216, 226), outline=(120, 126, 134), width=2)
d3.line([780, 790, 1010, 790], fill=(150, 156, 166), width=6)
txt(d3, (1062, 790), "6×M4深6 L板", 14, GREY)

# 手动 Z 台
box3((300, 1090, 500, 1140), (236, 240, 246), (120, 126, 134))
txt(d3, (400, 1115), "手动 Z 粗调", 16, GREY, "mm")
txt(d3, (400, 1170), "（拍前锁死）", 14, GREY, "mm")

# 手动 XY 台
box3((520, 1090, 800, 1140), (236, 240, 246), (120, 126, 134))
txt(d3, (660, 1115), "手动 XY 平移台（微分头）", 16, GREY, "mm")

# 样品
box3((540, 1040, 780, 1070), (255, 246, 222), (170, 120, 20), 2, 4)
txt(d3, (890, 1055), "样品", 18, (150, 100, 20))

# 物镜
box3((560, 890, 760, 1030), (226, 236, 250), NAVY, 3)
for yy in (910, 950, 990):
    d3.ellipse([600, yy - 16, 720, yy + 16], outline=BLUE, width=3)
txt(d3, (800, 930), "色散物镜", 20, NAVY, bold=True)
txt(d3, (800, 960), "19.6× / NA 0.44", 17, GREY)
txt(d3, (800, 988), "M26×36T", 16, GREY)
# WD 标注
d3.line([560, 1035, 520, 1035], fill=(150, 40, 40), width=2)
d3.line([520, 1030, 520, 1040], fill=(150, 40, 40), width=2)
txt(d3, (505, 1035), "WD 1.78–1.98", 15, (150, 40, 40), "rm")

# 镜筒
box3((540, 710, 780, 880), (240, 243, 248), NAVY, 3)
txt(d3, (660, 756), "1× 同轴镜筒 (400–1500 nm)", 15, NAVY, "mm", True)
txt(d3, (660, 788), "50:50 分束 / 内置聚光镜 / 246.4 mm", 12, GREY, "mm")
txt(d3, (660, 816), "中段 45×45×84（6×M4深6）", 12, GREY, "mm")

# 竖直平行同轴折角支管（偏心 49.9 mm，底部 45° 折角汇入镜筒下端）
box3((360, 790, 440, 875), (226, 233, 245), NAVY, 2, 6)
d3.polygon([(360, 875), (440, 875), (440, 895), (390, 895)], fill=(218, 226, 240), outline=NAVY)
d3.rectangle([440, 845, 540, 875], fill=(226, 233, 245), outline=NAVY, width=2)
txt(d3, (400, 832), "折角支管", 13, NAVY, "mm")
txt(d3, (485, 895), "偏心 49.9 mm", 13, GREY, "mm")

# 相机
box3((560, 560, 760, 690), (228, 232, 238), (60, 66, 74), 3)
d3.rectangle([590, 580, 730, 650], fill=(70, 78, 96))
txt(d3, (660, 615), "G3M662M", 17, (255, 255, 255), "mm", True)
txt(d3, (790, 622), "标准 C 口 17.526 mm", 15, GREY)
txt(d3, (790, 650), "2.9 µm / 960×960 ROI", 14, GREY)

# 竖直顶插照明支路（7 色 LED → 匀光棒 → Φ8×30 阶梯孔）
box3((335, 575, 465, 650), (255, 248, 225), (180, 140, 30))
for k, lam in enumerate([455, 475, 505, 525, 551, 585, 625]):
    cx = 360 + (k % 4) * 28
    cy = 598 + (k // 4) * 30
    d3.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=wave_rgb(lam), outline=(120, 90, 20))
txt(d3, (315, 612), "7 色 LED\n（外径 ≤Φ50）", 14, GREY, "rm")

box3((380, 675, 420, 765), (225, 242, 228), (40, 120, 70))
for k in range(4):
    d3.line([383, 690 + k * 20, 417, 690 + k * 20], fill=(150, 190, 165), width=2)
txt(d3, (315, 720), "Φ8 匀光棒 + 毛玻璃\n插入 Φ8×30 阶梯口", 13, GREY, "rm")
arrow3((400, 650), (400, 675), (170, 120, 30))
arrow3((400, 765), (400, 790), (170, 120, 30))
arrow3((440, 860), (540, 860), (170, 120, 30))

# 光路箭头（物镜 → 样品）
arrow3((660, 1030), (660, 1040), NAVY)

# 相机 → 笔记本（USB3）
elbow3([(760, 585), (1500, 585), (1500, 700)], (30, 90, 160))
txt(d3, (1120, 560), "USB 3.0（屏蔽线，独立供电 Hub）", 16, (30, 90, 160), "mm")

# 笔记本主控
box3((1520, 700, 1880, 820), (232, 236, 244), NAVY, 3)
txt(d3, (1700, 742), "现有笔记本电脑（主控）", 19, NAVY, "mm", True)
txt(d3, (1700, 775), "C++/Qt6 + ONNX Runtime (CUDA/CPU)", 14, GREY, "mm")
txt(d3, (1700, 800), "采集 · 标定 · 推理 · 3D 显示", 14, GREY, "mm")

# 显示输出
box3((1990, 700, 2230, 820), (240, 243, 248), (120, 126, 134), 2)
txt(d3, (2110, 740), "自带屏 / 演示大屏", 17, GREY, "mm")
txt(d3, (2110, 772), "全清晰图 / 深度图 / 3D", 14, GREY, "mm")
arrow3((1880, 760), (1990, 760), GREY)

# STM32
box3((1520, 990, 1880, 1100), (236, 240, 248), BLUE, 3)
txt(d3, (1700, 1027), "STM32 + 7 路恒流驱动", 18, NAVY, "mm", True)
txt(d3, (1700, 1057), "切灯 < 1 ms / 单路亮度可标定", 14, GREY, "mm")

# 12V 电源
box3((1600, 1210, 1800, 1290), (245, 245, 245), (120, 126, 134), 2)
txt(d3, (1700, 1250), "12 V / 5 A 恒流电源", 15, GREY, "mm")
arrow3((1700, 1210), (1700, 1100), (120, 126, 134))

# Mac → STM32
elbow3([(1640, 820), (1640, 990)], (30, 90, 160))
txt(d3, (1622, 905), "USB-串口", 14, (30, 90, 160), "rm")

# STM32 → LED（沿顶部走线，绕开光机）
elbow3([(1520, 1020), (1350, 1020), (1350, 505), (400, 505), (400, 575)],
       (170, 120, 30))
txt(d3, (860, 480), "7 路恒流 PWM → 分时点亮（独立 14 线）", 15, (170, 120, 30), "mm")

# 实验室标定回路
txt(d3, (60, 1400), "注：实验室标定与 CNN 训练阶段，由笔记本电脑连接纳米级 Z 台采真值，导出 .ccal 与 .onnx 两个文件供现场推理调用；成品演示不携带该 Z 台。",
    15, GREY)

im3.save(r"E:\比赛\挑战杯\01_技术方案_V3\配图\fig_v3_system.png", dpi=(220, 220))
print("saved fig_v3_system.png")
