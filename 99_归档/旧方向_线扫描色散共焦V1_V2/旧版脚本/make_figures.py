# -*- coding: utf-8 -*-
"""生成技术方案用的两张图: 光路示意图 + 色焦移曲线."""
import math
from PIL import Image, ImageDraw, ImageFont

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONTB = r"C:\Windows\Fonts\msyhbd.ttc"
OUT1 = r"E:\比赛\挑战杯\fig_layout.png"
OUT2 = r"E:\比赛\挑战杯\fig_zlambda.png"


def f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


# ---------------------------------------------------------------- 图1 光路
W, H = 1500, 1080
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)

BLUE = (31, 78, 160)
GREY = (90, 90, 90)
LGREY = (200, 200, 200)
RED = (190, 40, 40)
GREEN = (20, 120, 70)


def txt(x, y, s, size=22, fill=(0, 0, 0), anchor="lm", bold=False):
    d.text((x, y), s, font=f(size, bold), fill=fill, anchor=anchor)


def box(x0, y0, x1, y1, fill=(238, 242, 250), outline=BLUE, w=2):
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=w)


def lens(cx, cy, h, w=16, color=BLUE):
    d.ellipse([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2],
              outline=color, width=3)


def arrow(x0, y0, x1, y1, color=RED, w=3, head=12):
    d.line([x0, y0, x1, y1], fill=color, width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    for s in (+1, -1):
        d.line([x1, y1,
                x1 - head * math.cos(ang + s * 0.42),
                y1 - head * math.sin(ang + s * 0.42)], fill=color, width=w)


# 主光轴
AX = 640
d.line([AX, 930, AX, 240], fill=LGREY, width=2)

# 样品
box(AX - 150, 905, AX + 150, 925, fill=(255, 246, 220), outline=(170, 120, 20))
txt(AX + 175, 915, "样品 / 样品台", 21)
# 物镜
BOX_OBJ_Y0, BOX_OBJ_Y1 = 790, 875
box(AX - 75, BOX_OBJ_Y0, AX + 75, BOX_OBJ_Y1, fill=(226, 236, 250))
for yy in (805, 835, 865):
    lens(AX, yy, 34)
txt(AX - 95, 820, "色散物镜", 22, bold=True, anchor="rm")
txt(AX - 95, 848, "19.6×  NA 0.44", 19, fill=GREY, anchor="rm")
txt(AX - 95, 872, "WD 1.78–1.98 mm", 19, fill=GREY, anchor="rm")
txt(AX - 95, 896, "色焦移 199 µm", 19, fill=RED, anchor="rm")

# 分束立方
BS = [AX - 62, 690, AX + 62, 790]
d.rectangle(BS, outline=BLUE, width=3, fill=(236, 240, 248))
d.line([BS[0], BS[3], BS[2], BS[1]], fill=BLUE, width=3)
txt(AX + 80, 742, "50:50 分束立方", 21)

# 管镜
lens(AX, 640, 70, 20)
txt(AX + 40, 640, "管镜 f=200", 21)
# 狭缝
d.rectangle([AX - 55, 566, AX - 6, 574], fill=(40, 40, 40))
d.rectangle([AX + 6, 566, AX + 55, 574], fill=(40, 40, 40))
txt(AX + 70, 570, "共焦狭缝 15 µm", 21, fill=GREEN)

# 准直镜
lens(AX, 500, 60, 18)
txt(AX + 40, 500, "准直镜 f=50", 21)
# 光栅
box(AX - 46, 420, AX + 46, 452, fill=(255, 240, 240), outline=RED)
for k in range(9):
    xx = AX - 40 + k * 10
    d.line([xx, 422, xx - 14, 450], fill=RED, width=2)
txt(AX + 70, 436, "透射光栅 600 l/mm", 21, fill=RED)
# 成像镜
lens(AX, 360, 60, 18)
txt(AX + 40, 360, "成像镜 f=50", 21)
# 相机
box(AX - 85, 240, AX + 85, 320, fill=(228, 228, 228), outline=(60, 60, 60))
d.rectangle([AX - 30, 250, AX + 30, 310], fill=(90, 90, 110))
txt(AX + 105, 280, "GPM174M", 22, bold=True)
txt(AX + 105, 306, "1920×1200  5.86 µm", 18, fill=GREY)

# 光谱展开示意（相机内）
for k in range(6):
    xx = AX - 26 + k * 10
    d.rectangle([xx, 292, xx + 7, 308], fill=(120, 160, 220))
txt(AX + 105, 332, "空间×光谱", 18, fill=GREY)

# 照明支路
LX = 150
box(120, 712, 190, 762, fill=(255, 250, 200), outline=(180, 150, 20))
txt(155, 785, "白光 LED", 20, anchor="ma")
lens(250, 737, 50, 16)
txt(250, 785, "准直镜", 19, anchor="ma")
box(300, 722, 330, 752, fill=(220, 240, 220), outline=(30, 120, 60))
txt(315, 785, "匀光片", 19, anchor="ma")
d.line([190, 737, 232, 737], fill=RED, width=3)
d.line([268, 737, 300, 737], fill=RED, width=3)
d.line([330, 737, BS[0], 737], fill=RED, width=3)
arrow(400, 737, 470, 737)
txt(470, 700, "照明", 18, fill=RED, anchor="ma")

# 光路箭头
arrow(AX, 690, AX, 800, color=BLUE, w=3)
arrow(AX, 690, AX, 790, color=BLUE, w=3)
d.line([AX, 790, AX, 905], fill=BLUE, width=2)
d.line([AX - 8, 860, AX + 8, 860], fill=BLUE, width=2)
arrow(AX, 640, AX, 690, color=BLUE)
arrow(AX, 574, AX, 640, color=BLUE)
arrow(AX, 500, AX, 566, color=BLUE)
arrow(AX, 452, AX, 500, color=BLUE)
arrow(AX, 420, AX, 360, color=BLUE)
arrow(AX, 310, AX, 320, color=BLUE)

# 标题
txt(60, 60, "共光轴线扫描色散共焦显微系统 · 光路", 34, bold=True)
txt(60, 110, "照明与探测共用同一物镜；深度由峰值波长编码，Z 轴不动", 21, fill=GREY)

# 图例
d.rectangle([60, 960, 84, 976], fill=(255, 255, 255), outline=RED, width=2)
txt(92, 968, "光路", 19)
d.rectangle([200, 960, 224, 976], fill=(255, 255, 255), outline=GREEN, width=2)
txt(232, 968, "共焦门", 19)
d.rectangle([360, 960, 384, 976], fill=(255, 255, 255), outline=BLUE, width=2)
txt(392, 968, "成像/光谱", 19)

d.rectangle([40, 40, W - 40, H - 40], outline=(230, 230, 230), width=2)
im.save(OUT1, dpi=(300, 300))
print("saved", OUT1)

# ---------------------------------------------------------------- 图2 z(lambda)
W2, H2 = 1500, 900
im2 = Image.new("RGB", (W2, H2), "white")
d2 = ImageDraw.Draw(im2)
L, R, T, B = 150, 1380, 110, 730

C3, C2, C1, C0 = 9.3199e-6, -0.00301373, 0.915038, -0.620951


def zl(l):
    dd = l - 550.0
    return ((C3 * dd + C2) * dd + C1) * dd + C0


xmin, xmax, ymin, ymax = 440, 660, -145, 85


def px(l):
    return L + (l - xmin) * (R - L) / (xmax - xmin)


def py(z):
    return B - (z - ymin) * (B - T) / (ymax - ymin)


# 网格
for l in range(450, 651, 20):
    d2.line([px(l), T, px(l), B], fill=(235, 235, 235), width=1)
    d2.text((px(l), B + 12), str(l), font=f(19), fill=(60, 60, 60), anchor="ma")
for z in range(-140, 81, 20):
    d2.line([L, py(z), R, py(z)], fill=(235, 235, 235), width=1)
    d2.text((L - 12, py(z)), "%+d" % z, font=f(19), fill=(60, 60, 60), anchor="rm")
d2.line([L, B, R, B], fill=(0, 0, 0), width=2)
d2.line([L, T, L, B], fill=(0, 0, 0), width=2)
d2.line([L, py(0), R, py(0)], fill=(180, 180, 180), width=2)
d2.text((R + 8, py(0)), "z=0", font=f(18), fill=(120, 120, 120), anchor="lm")

# 曲线
pts = [(px(l), py(zl(l))) for l in [440 + 0.5 * k for k in range(441)]]
d2.line(pts, fill=(30, 80, 180), width=4)

# 16 片滤光片采样点 (450-600 nm, 10 nm)
for i in range(16):
    l = 450 + 10 * i
    x, y = px(l), py(zl(l))
    d2.line([x, B, x, y], fill=(210, 120, 120), width=1)
    d2.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(200, 50, 50))
# 650 端点
x, y = px(650), py(zl(650))
d2.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(200, 50, 50), width=3)

d2.text((px(520), py(-78)), "16 片 10 nm 滤光片\n(450–600 nm)", font=f(20),
        fill=(170, 40, 40), anchor="la")
d2.text((px(630), py(zl(630)) - 60), "z(650)=+70 µm", font=f(19), fill=(30, 80, 180))
d2.line([px(470), py(-108), px(452), py(-130)], fill=(30, 80, 180), width=2)
d2.text((px(472), py(-108)), "z(450)=−132 µm", font=f(19), fill=(30, 80, 180), anchor="lm")

d2.text((L + 60, 32), "色散物镜的色焦移曲线 z(λ)", font=f(32, True), fill=(0, 0, 0))
d2.text((L, 86), "端点跨度 202 µm；dz/dλ 由 1.80 µm/nm 降到 0.59 µm/nm，非线性 3:1",
        font=f(20), fill=(90, 90, 90))
d2.text((760, B + 56), "波长 λ / nm", font=f(22), fill=(0, 0, 0), anchor="ma")
d2.text((L - 60, T + 6), "z / µm", font=f(22), fill=(0, 0, 0), anchor="rm")

# 右侧注释框
bx0, by0 = 1010, 430
d2.rectangle([bx0, by0, bx0 + 350, by0 + 190], outline=(200, 200, 200), width=2,
             fill=(252, 252, 252))
lines = ["等波长间隔 ≠ 等深度间隔", "蓝端 10 nm ≈ 18 µm", "红端 10 nm ≈ 6 µm",
         "→ 滤光片需按 z 等间隔挑波长"]
for i, s in enumerate(lines):
    d2.text((bx0 + 16, by0 + 18 + i * 40), s, font=f(19, i == 0),
            fill=(60, 60, 60) if i else (0, 0, 0))

im2.save(OUT2, dpi=(300, 300))
print("saved", OUT2)
