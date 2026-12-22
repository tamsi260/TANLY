# -*- coding: utf-8 -*-
"""
V5.3 交付包生成与独立验证脚本 (delivery.py)
- 输出目录: V5/V5_3_交付/
- 包含:
  1. 01_FFC核对与测点.csv (Type-A 同向 C 型折返 FFC 28 针 1:1 物理映射 + 断言校验)
  2. 02_逐灯测量.csv (7 通道共阳串联测点)
  3. 03_装配定位.csv (PCB1/PCB3 器件坐标与角度)
  4. 04_BOM与采购清单_V5_3.csv (XP-E2 + Molex 52271/1A FPC + Type-A FFC + 7 鳍 U 槽黑化盖 + 避铜座)
  5. 钢网评审/PCB1.GTP (XP-E2 官方三段式分格热焊盘 1.01 × 0.75 mm × 3, 筋宽 0.25 mm)
  6. 钢网评审/PCB3.GTP (42 个 SMD 开窗)
  7. 双板布局_V5_3.png (双层色彩区分高清布局校验图)
  8. V5_3_FPC_XPE2.epro2 + 00_V5_3_assembly.step + FPC_V5_3_envelope.step
"""
import csv
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from layout import *

OUT = Path(__file__).resolve().parent
F = OUT / 'V5_3_交付'
F.mkdir(exist_ok=True)
(F / '钢网评审').mkdir(exist_ok=True)


def table(name, rows):
    with (F / f'{name}.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)


A = {n: full(n) for n in [1, 3]}
P, Q = A[1][3], A[3][3]

# 1. FFC 28 针 1:1 物理核对与测点
conn = [['FPC连接器', 'PCB1针', 'PCB3针', '3D_X_mm', '灯珠', '电极', 'PCB1网络', 'PCB3网络', '测点(过孔复用)', '测点X_mm', '测点Y_mm']]
LED = {}
for J, p, d, pol, net, x, y in P:
    q = next(i for i in Q if i[0] == J and round(i[5], 2) == round(x, 2))
    assert q[2:4] == (d, pol), f'FFC mismatch at {J} X={x}: PCB1={(d, pol)} vs PCB3={q[2:4]}'
    assert p + q[1] == 15, f'Pin number mirror error: {p} + {q[1]} != 15'
    T = next(t for t in A[3][4] if round(t[1], 2) == round(q[5], 2) and t[2] * q[6] > 0)
    assert T[0] == q[4]
    LED[d, pol] = (q[4], T[3])
    conn.append([J, p, q[1], round(x, 2), d, pol, net, q[4], T[3], round(T[1], 3), round(T[2], 3)])
assert len(set((i[0], i[2]) for i in conn[1:])) == 28
table('01_FFC核对与测点', conn)

# 2. 逐灯测量
m = [['通道', 'nm', '第一颗', 'A', 'K', '第二颗', 'A', 'K', '驱动端J1针']]
for j in range(1, 8):
    a, b = [l for l in leds if int(l[1]) == j]
    L = [LED[l[0], p] for l in [a, b] for p in 'AK']
    assert [v[0] for v in L] == ['V_COM', f'CH{j}_MID', f'CH{j}_MID', f'CH{j}_N']
    m.append([j, a[2], a[0], L[0][1], L[1][1], b[0], L[2][1], L[3][1], j + 1])
table('02_逐灯测量', m)

# 3. 装配定位
table(
    '03_装配定位',
    [['PCB', '位号', '型号', 'X_mm', 'Y_mm', '角度_度']]
    + [[n, ref, k, round(x, 3), round(y, 3), round(t, 3)] for n in A for ref, k, x, y, t, arr in A[n][0]],
)

# 4. BOM 与采购清单 V5.3
table(
    '04_BOM与采购清单_V5_3',
    [
        ['序号', '名称', '规格/型号', '数量', '装配方式', '备注'],
        [1, '7色 LED 灯珠', 'Cree XLamp XP-E2 (3535, 3.45×3.45 mm, 电中性热焊盘)', 14, '热台回流焊 (PCB1)', '按 CLD-DS56 Rev 17; 最大直流 1000 mA, 日常建议 500-700 mA'],
        [2, 'FPC 连接器', '1.0 mm 间距 14P 1A 卧贴下接 ZIF (参考 Molex 52271-1479 / 国产 1A 翻盖下接)', 4, '手工/热台焊接', '采购必核: 额定 ≥1.0 A、下接、本体深 ≤5.2 mm、焊耳坐标 ±8.80/+2.35 mm'],
        [3, 'FFC 扁平排线', '1.0 mm 间距 14P 0.10 mm 加厚铜 同向 (Type-A), 长 45-50 mm', 2, '免焊直插', 'C 型外折返 R≈3.8 mm, 总 Y 跨度 56.9 mm'],
        [4, '驱动接口插座', 'PH2.0-8P 卧贴 (J1)', 1, '手工焊接 (PCB3)', '与原 PCB2 驱动板 100% 兼容'],
        [5, 'PCB1 铝基板', '1.0 mm 单面铝基 1oz, 45×49 mm, 白色高反阻焊, 原生三段式钢网', 1, '嘉立创裸板打样', '真 1 层板 + NPTH 孔, 必选白油 (17.1% 出光效率)'],
        [6, 'PCB3 转接板', '1.6 mm 双面 FR-4 1oz, 52×49 mm, 中央 Φ25 mm 通风孔, 51 过孔 1:1 换序', 1, '嘉立创裸板打样', '无风扇孔; 若用 6 层沉金券需 10×10 cm 券并加内层平衡铜'],
        [7, '散热压盖', '黑色阳极氧化铝 7 片宽间隙鳍 (开放式 U 槽 r=2.90 mm, ±2 鳍截断)', 1, 'CNC/铝加工', '必做黑阳极氧化! 700 mA 轮询稳态 Tj ≈ 68-76 °C'],
        [8, '铝机座', '02_V5_seat (槽宽 22.5 mm + 0.40 mm 环形避铜台阶)', 1, 'CNC/铝加工', '可选夹垫 0.15 mm Kapton 绝缘环'],
        [9, '导热垫片与紧固', 'TIM 0.2 mm (Φ35.2) + M2.5 六角铜柱 L=15 mm + M2.5 螺钉/尼龙绝缘垫片', 1, '夹装/锁紧', 'PCB3 螺钉下方必须垫 M2.5 尼龙绝缘垫片'],
    ],
)

# 5. 生成钢网评审 Gerber (.GTP)
for n in [1, 3]:
    C, c, r, p, tp, silk, v = A[n]
    stencil = [f'G04 V5.3 PCB{n} stencil review (mm), XP-E2 3-pane thermal opening, no test points*', '%FSLAX45Y45*%', '%MOMM*%', '%ADD10C,0.1*%', 'D10*', 'G01*']

    def emit_poly(coords):
        stencil.append('G36*')
        for j, (px, py) in enumerate(coords):
            stencil.append('X%dY%dD0%d*' % (round((50.8 + px) * 1e5), round((50.8 + py) * 1e5), 1 if j else 2))
        stencil.append('G37*')

    for a, g, k, t in c:
        if t in ('wire', 'tp', 'via'):
            continue
        if n == 1 and t.startswith('D') and t.endswith('_3'):
            # XP-E2 官方三段式分格热焊盘钢网: 1.01 × 0.75 mm × 3, 筋宽 0.25 mm
            ref = t.split('_')[0]
            comp = next(x for x in C if x[0] == ref)
            cx, cy, ang = comp[2], comp[3], comp[4]
            for yc in (-1.00, 0.00, 1.00):
                pane = [(-0.505, yc - 0.375), (0.505, yc - 0.375), (0.505, yc + 0.375), (-0.505, yc + 0.375), (-0.505, yc - 0.375)]
                emit_poly([(cx + u, cy + vv) for u, vv in [rotate(pt, ang) for pt in pane]])
        else:
            poly = g.buffer(-0.04, join_style=2) if t.startswith(('D', 'JA', 'JB')) else g
            if not poly.is_empty:
                emit_poly(list(poly.exterior.coords))

    n_ap = stencil.count('G36*')
    (F / '钢网评审' / f'PCB{n}.GTP').write_text('\n'.join(stencil + ['M02*', '']), encoding='ascii')
    print(f'PCB{n} stencil apertures = {n_ap}')

# 6. 复制工程与 STEP 文件
for fname in ['V5_3_FPC_XPE2.epro2']:
    src = OUT / fname
    if src.exists():
        shutil.copy2(src, F / fname)
for fname in ['00_V5_3_assembly.step', 'FPC_V5_3_envelope.step', '03_fin_cap.step', '02_V5_seat.step', '06_PCB1.step', '10_PCB3.step']:
    src = OUT / 'CAD' / fname
    if src.exists():
        shutil.copy2(src, F / fname)

# 7. 生成高清双板布局图 双板布局_V5_3.png
im = Image.new('RGB', (2100, 1200), '#f0f5f5')
pen = ImageDraw.Draw(im)


def label(x, y, t, size=28, fill='#173c48'):
    pen.text((x, y), t, fill=fill, font=ImageFont.truetype('C:/Windows/Fonts/Dengb.ttf', size), anchor='mm')


for n in [1, 3]:
    C, c, r, p, tp, silk, v = A[n]
    X = 530 if n == 1 else 1525
    Y = 605

    def pos(x, y):
        return X + x * 17, Y - y * 17

    def shape(g, col):
        pen.polygon([pos(x, y) for x, y in g.exterior.coords], fill=col)

    shape(board(n), '#153e46' if n == 1 else '#124e50')
    for x, y in holes:
        shape(Point(x, y).buffer(1.4), '#f0f5f5')
    if n == 3:
        shape(Point(0, 0).buffer(12.5), '#f0f5f5')
    for fx, fy in fiducials[n]:
        shape(Point(fx, fy).buffer(0.5), '#f5d76e')
    # Draw Bottom layer first (blue), then Top layer (teal/coral), then pads/vias
    for a, g, k, t in sorted(c, key=lambda z: (0 if z[2] == 2 else (1 if z[3] == 'wire' else 2))):
        if t == 'via':
            col = '#ffe066'
        elif t == 'wire':
            if a == 'V_COM':
                col = '#fa8663' if k == 1 else '#d96342'
            else:
                col = '#76bfad' if k == 1 else '#4fa3d9'
        else:
            col = '#ffda83'
        shape(g, col)
    # Drill dots for vias
    for _net, vx, vy, hd, _pd in v:
        shape(Point(vx, vy).buffer(hd / 2), '#124e50')
    for t, x, y in silk:
        label(*pos(x, y), t, 16, 'white')
    if n == 3:
        label(X, Y - 24, 'PCB3 V5.3  /  Ø25 mm', 30)
        label(X, Y + 18, '1:1 FFC 换序  ·  51 过孔', 20)
        label(X, Y + 54, '蓝=底层  绿=顶层  橙=V_COM  黄=过孔', 16, '#2b5868')
    label(X, 75, '01   PCB1 真单面铝基灯板  /  Cree XP-E2 官方三段钢网' if n == 1 else '03   PCB3 双面串联转接板  /  1:1 Type-A FFC 换序', 32)
    label(X, 1125, '14 × XP-E2  ·  真 1 层 + NPTH  ·  白油阻焊' if n == 1 else '7/7 回路直通闭环通过  ·  线宽 0.38/0.80 mm  ·  纯被动散热', 24)

im.save(F / '双板布局_V5_3.png')
im.resize((1050, 600)).save(OUT / 'boards_v5_3.png')
print('Saved V5_3_交付 pack successfully.')
