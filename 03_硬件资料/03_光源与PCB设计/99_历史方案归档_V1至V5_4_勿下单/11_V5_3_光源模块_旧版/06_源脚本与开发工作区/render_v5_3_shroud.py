# -*- coding: utf-8 -*-
"""
V5.3 带外壳装配效果图渲染脚本 (render_v5_3_shroud.py)
输出: V5_3_带外壳装配效果图.png (三联图：带外壳等轴测 / Y>=0 半剖透视图 / 与 1× 同轴镜筒对接图)
"""
from pathlib import Path
import shutil
import shroud as sh
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from math import cos, sin, radians

OUT = Path(__file__).resolve().parent
DELIV = OUT / 'V5_3_交付'
cad = sh.cad


def xy(r, t):
    return r * cos(radians(t)), r * sin(radians(t))


def tris(s, defl=0.45, ang=0.45):
    BRepMesh_IncrementalMesh(s, defl, False, ang, True)
    it = TopExp_Explorer(s, TopAbs_FACE)
    while it.More():
        face = TopoDS.Face(it.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri:
            T = loc.Transformation()
            pts = np.array([tri.Node(i).Transformed(T).Coord() for i in range(1, tri.NbNodes() + 1)])
            ids = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)], dtype=int) - 1
            if len(ids):
                if face.Orientation() == TopAbs_REVERSED:
                    ids = ids[:, ::-1]
                yield pts[ids]
        it.Next()


def render_items(items, ang, elev, scale, W, H, center=(0.0, 0.0, 42.0), cy_ratio=0.52, bg=(247, 249, 250)):
    u = np.r_[xy(1.0, ang + 90.0), 0.0]
    w = np.r_[xy(cos(radians(elev)), ang), sin(radians(elev))]
    v = np.cross(w, u)
    M = np.array([u, -v, w]).T
    c0 = np.array(center, dtype=float)
    shift = np.array([W * 0.50, H * cy_ratio, 0.0])

    rgb = np.full((H, W, 3), bg, dtype=np.uint8)
    depth = np.full((H, W), -1e12, dtype=np.float64)
    light_dir = np.array([-0.48, -0.58, 0.66])
    light_dir /= np.linalg.norm(light_dir)

    for solid, hex_col, alpha in items:
        col = np.array([int(hex_col[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
        for batch in tris(solid):
            q = (batch - c0) @ M
            normals = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            q = q * scale + shift
            for tri, n in zip(q, normals):
                if n[2] >= -1e-10:
                    continue
                nn = np.linalg.norm(n)
                if nn < 1e-12:
                    continue
                nl = -n / nn
                shade = 0.40 + 0.50 * max(0.0, float(np.dot(nl, light_dir))) + 0.14 * max(0.0, float(nl[2]))
                c_u8 = np.clip(col * shade, 0, 255).astype(np.uint8)

                l = max(int(tri[:, 0].min()), 0)
                r = min(int(tri[:, 0].max()) + 1, W)
                t = max(int(tri[:, 1].min()), 0)
                b = min(int(tri[:, 1].max()) + 1, H)
                if l >= r or t >= b:
                    continue

                a, b1, c1 = tri
                dx, dy, dz = b1 - a
                ex, ey, ez = c1 - a
                det = dx * ey - dy * ex
                if abs(det) < 1e-12:
                    continue
                yy, xx = np.ogrid[t:b, l:r]
                x = xx - a[0]
                y = yy - a[1]
                U = (x * ey - y * ex) / det
                V = (y * dx - x * dy) / det
                D = depth[t:b, l:r]
                ZZ = a[2] + U * dz + V * ez
                if alpha >= 0.99:
                    mask = (U >= -1e-7) & (V >= -1e-7) & (U + V <= 1.0000001) & (ZZ > D)
                    D[mask] = ZZ[mask]
                    rgb[t:b, l:r][mask] = c_u8
                else:
                    mask = (U >= -1e-7) & (V >= -1e-7) & (U + V <= 1.0000001) & (ZZ > D)
                    sub = rgb[t:b, l:r]
                    sub[mask] = (sub[mask] * (1.0 - alpha) + c_u8 * alpha).astype(np.uint8)
    return Image.fromarray(rgb)


shroud_shape = sh.build_shroud()
strip = cad.box(-7.5, 21.8, 48.05, 15.0, 2.7, 0.30)
for obj in [
    sh.elbow(52.00, False),
    cad.box(-7.5, 28.15, 52.00, 15.0, 0.30, 16.80),
    sh.elbow(68.80, True),
    cad.box(-7.5, 21.8, 72.45, 15.0, 2.7, 0.30),
]:
    strip = cad.add(strip, obj)
ffc_b = strip
ffc_a = cad.rot(strip, 180)

COLOR = {
    '01_PTFE': 'e2f3f0',
    '02_V5_seat': '6b8396',
    '03_fin_cap': '262b30',
    '04_rim': 'c8e2dc',
    '05_diffuser': 'f0b84e',
    '06_PCB1': 'eceff1',
    '07_TIM': '5a6c73',
    '08_spring': '25394c',
    '09_rod': '54c4dc',
    '10_PCB3': '1b6b46',
    'J1_PH2': 'd9d3c4',
    'FPC': 'd98a3c',
    'CONN': '3a4552',
    'LED': 'f5b027',
    'HW': 'a8b2bd',
    'SHROUD': '434c56',  # 哑光钛灰/深炭灰上壳
    'TUBE': '93a8b8',
}


def color_of(k):
    if k in COLOR:
        return COLOR[k]
    if k.startswith('D'):
        return COLOR['LED']
    if k.startswith(('JA', 'JB')):
        return COLOR['CONN']
    if k.startswith(('post', 'bolt')):
        return COLOR['HW']
    return '8899a6'


bolts_long = [
    cad.add(cad.cyl(1.25, 49.5, 79.3, hx, hy), cad.cyl(2.25, 79.2, 81.7, hx, hy))
    for hx, hy in cad.holes
]

W, H = 800, 840

# Panel 1: Isometric with matte titanium-grey shroud
items1 = [(v, color_of(k), 1.0) for k, v in cad.solids.items() if not k.startswith('bolt')]
items1 += [(ffc_a, COLOR['FPC'], 1.0), (ffc_b, COLOR['FPC'], 1.0), (shroud_shape, COLOR['SHROUD'], 1.0)]
items1 += [(b, COLOR['HW'], 1.0) for b in bolts_long]
img1 = render_items(items1, ang=-38, elev=28, scale=7.6, W=W, H=H, center=(1.0, 0.0, 36.0), cy_ratio=0.54)

# Panel 2: Half-section (Y >= 0) showing FFC hidden inside pod, airflow chimney, and flush M2.5 screw bosses
cut_box = cad.box(-40.0, 0.0, -25.0, 85.0, 45.0, 120.0)
items2 = []
for k, v in cad.solids.items():
    if k.startswith('bolt'):
        continue
    if k in ('01_PTFE', '02_V5_seat', '03_fin_cap', '04_rim', '05_diffuser', '06_PCB1', '07_TIM', '08_spring', '10_PCB3'):
        items2.append((cad.inter(v, cut_box), color_of(k), 1.0))
    elif k == '09_rod':
        items2.append((v, color_of(k), 1.0))
    elif k.startswith('D'):
        if cad.vol(cad.inter(v, cut_box)) > 0.5:
            items2.append((v, color_of(k), 1.0))
    elif k in ('JB1', 'JB3', 'J1_PH2', 'post0', 'post1'):
        items2.append((v, color_of(k), 1.0))
items2 += [(ffc_b, COLOR['FPC'], 1.0), (cad.inter(shroud_shape, cut_box), COLOR['SHROUD'], 1.0)]
items2 += [(bolts_long[0], COLOR['HW'], 1.0), (bolts_long[1], COLOR['HW'], 1.0)]
img2 = render_items(items2, ang=-82, elev=12, scale=8.8, W=W, H=H, center=(1.5, 0.0, 50.0), cy_ratio=0.56)

# Panel 3: With official 1× optical tube
tube_file = sorted(next(OUT.parent.parent.parent.glob('02_*光学*')).glob('*.stp'))[0]
tube_shape = cad.align(tube_file)
items3 = list(items1) + [(tube_shape, COLOR['TUBE'], 0.30)]
img3 = render_items(items3, ang=-14, elev=12, scale=4.9, W=W, H=H, center=(-2.0, 0.0, 24.0), cy_ratio=0.56)

canvas = Image.new('RGB', (W * 3, H + 105), '#f7f9fa')
canvas.paste(img1, (0, 58))
canvas.paste(img2, (W, 58))
canvas.paste(img3, (W * 2, 58))
d = ImageDraw.Draw(canvas)
font_b = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 25)
font_s = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
d.line((W, 20, W, H + 62), fill='#d0dce2', width=2)
d.line((W * 2, 20, W * 2, H + 62), fill='#d0dce2', width=2)
for i, t in enumerate([
    '01   带外壳总装等轴测（哑光钛灰打印件）',
    '02   外壳纵剖视图（Y ≥ 0 半剖）',
    '03   与 1× 同轴镜筒对接（净空 3.40 mm，0 干涉）',
]):
    d.text((i * W + 28, 18), t, font=font_b, fill='#122f41')
d.text(
    (28, H + 68),
    '11_V5_3_shroud：重约 22.8 g（PETG / 哑光黑树脂无支撑倒置打印）  |  零改动兼容原 PCB1/PCB3/机座/散热盖  |  ±Y 圆角护耳包覆 FFC  |  顶格栅 + 侧百叶烟囱散热  |  复用 4×M2.5 沉头共孔锁紧',
    font=font_s,
    fill='#2c4654',
)
out_png = OUT / 'V5_3_带外壳装配效果图.png'
canvas.save(out_png)
shutil.copy2(out_png, DELIV / out_png.name)
print('Saved', out_png.name)
