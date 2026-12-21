# -*- coding: utf-8 -*-
"""
V5.3 3D 装配体渲染脚本 (render_v5_3_assembly.py)
基于 OpenCascade BRepMesh + NumPy Z-Buffer 光栅化 + PIL 中文标注，输出：
1. V5_3_装配与剖视图.png (三联图：总装等轴测 / Y>=0 半剖视图 / 整机侧视与镜筒对接图)
2. V5_3_爆炸分解图.png   (沿 Z 轴爆炸分解等轴测 + 编号引线说明)
"""
from pathlib import Path
import layout  # adds Shapely & OCP temp paths to sys.path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Pnt, gp_Dir, gp_Ax1, gp_Trsf, gp_Vec
from math import cos, sin, radians

OUT = Path(__file__).resolve().parent
CAD_DIR = OUT / 'CAD'
DELIV = OUT / 'V5_3_交付'
DELIV.mkdir(exist_ok=True)


def load_step(p):
    r = STEPControl_Reader()
    r.ReadFile(str(p))
    r.TransferRoots()
    return r.OneShape()


def make_box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), dx, dy, dz).Shape()


def move_z(s, dz):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(0, 0, dz))
    return BRepBuilderAPI_Transform(s, tr, True).Shape()


def align_tube(f):
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), radians(180))
    tr.SetTranslationPart(gp_Vec(-49.9, 0, -68.6))
    return BRepBuilderAPI_Transform(load_step(f), tr, True).Shape()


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


def xy(r, t):
    return r * cos(radians(t)), r * sin(radians(t))


def render_items(items, ang, elev, scale, W, H, center=(0.0, 0.0, 38.0), cy_ratio=0.52, bg=(247, 249, 250)):
    """Z-buffer rasterizer with directional + hemisphere lighting."""
    u = np.r_[xy(1.0, ang + 90.0), 0.0]
    w = np.r_[xy(cos(radians(elev)), ang), sin(radians(elev))]
    v = np.cross(w, u)
    M = np.array([u, -v, w]).T
    c0 = np.array(center, dtype=float)

    rgb = np.full((H, W, 3), bg, dtype=np.uint8)
    depth = np.full((H, W), -1e12, dtype=np.float64)
    light_dir = np.array([-0.48, -0.58, 0.66])
    light_dir /= np.linalg.norm(light_dir)

    for solid, hex_col, alpha in items:
        col = np.array([int(hex_col[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
        for batch in tris(solid):
            q = (batch - c0) @ M
            normals = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            q = q * scale + np.array([W * 0.50, H * cy_ratio, 0.0])
            for tri, n in zip(q, normals):
                if n[2] >= -1e-10:
                    continue
                nn = np.linalg.norm(n)
                if nn < 1e-12:
                    continue
                nl = -n / nn
                shade = 0.42 + 0.48 * max(0.0, float(np.dot(nl, light_dir))) + 0.14 * max(0.0, float(nl[2]))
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


def project_pt(pt, ang, elev, scale, W, H, center=(0.0, 0.0, 38.0), cy_ratio=0.52):
    u = np.r_[xy(1.0, ang + 90.0), 0.0]
    w = np.r_[xy(cos(radians(elev)), ang), sin(radians(elev))]
    v = np.cross(w, u)
    M = np.array([u, -v, w]).T
    q = (np.array(pt, dtype=float) - np.array(center, dtype=float)) @ M
    return int(q[0] * scale + W * 0.50), int(q[1] * scale + H * cy_ratio)


# Load all V5.3 solids directly from cad/fpc
import cad
solids = dict(cad.solids)

# Add C-loop Type-A FFC strips (without re-running fpc.py saves)
def elbow(z, top):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2
    def tube(r):
        return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-7.5, 24.5, z), gp_Dir(1, 0, 0)), r, 15.0).Shape()
    return cad.inter(cad.diff(tube(3.95), tube(3.65)), make_box(-8.0, 24.5, z if top else z - 5.0, 16.0, 5.0, 5.0))

strip = make_box(-7.5, 21.8, 48.05, 15.0, 2.7, 0.30)
for obj in [
    elbow(52.00, False),
    make_box(-7.5, 28.15, 52.00, 15.0, 0.30, 16.80),
    elbow(68.80, True),
    make_box(-7.5, 21.8, 72.45, 15.0, 2.7, 0.30),
]:
    strip = cad.add(strip, obj)
ffc_b = strip
ffc_a = cad.rot(strip, 180)

COLOR = {
    '01_PTFE': 'e2f3f0',
    '02_V5_seat': '6b8396',
    '03_fin_cap': '2f363d',  # 黑色阳极氧化铝
    '04_rim': 'c8e2dc',
    '05_diffuser': 'f0b84e',
    '06_PCB1': 'eceff1',     # 白色高反阻焊铝基板
    '07_TIM': '5a6c73',
    '08_spring': '25394c',
    '09_rod': '54c4dc',
    '10_PCB3': '1b6b46',     # 绿色双面 FR-4
    'J1_PH2': 'd9d3c4',
    'FPC': 'd98a3c',         # 橙色聚酰亚胺 FFC
    'CONN': '3a4552',        # FPC 连接器
    'LED': 'f5b027',         # XP-E2 LED
    'HW': '9ea8b3',          # 铜柱 / 螺钉
    'TUBE': '93a8b8',        # 镜筒半透明示意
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


font_b = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
font_m = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
font_s = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)

# ==================== 图 1：V5_3_装配与剖视图.png ====================
W1, H1 = 800, 860
# Panel 1: Full isometric assembly (with both C-loop FFCs)
items_iso = [(v, color_of(k), 1.0) for k, v in solids.items()]
items_iso += [(ffc_a, COLOR['FPC'], 1.0), (ffc_b, COLOR['FPC'], 1.0)]
img1 = render_items(items_iso, ang=-42, elev=28, scale=8.2, W=W1, H=H1, center=(1.0, 0.0, 34.0), cy_ratio=0.53)

# Panel 2: Half section (Y >= 0 kept, cut through optical axis & 02_V5_seat copper relief)
cut_box = make_box(-40.0, 0.0, -25.0, 85.0, 45.0, 115.0)
items_sec = []
for k, v in solids.items():
    if k in ('01_PTFE', '02_V5_seat', '03_fin_cap', '04_rim', '05_diffuser', '06_PCB1', '07_TIM', '08_spring', '10_PCB3'):
        items_sec.append((cad.inter(v, cut_box), color_of(k), 1.0))
    elif k == '09_rod':
        items_sec.append((v, color_of(k), 1.0))
    elif k.startswith('D'):
        # Keep LEDs on Y >= 0 side
        idx = int(k[1:])
        s_cut = cad.inter(v, cut_box)
        if cad.vol(s_cut) > 0.5:
            items_sec.append((v, color_of(k), 1.0))
    elif k in ('JB1', 'JB3', 'J1_PH2', 'post0', 'post1', 'bolt0', 'bolt1'):
        items_sec.append((v, color_of(k), 1.0))
items_sec.append((ffc_b, COLOR['FPC'], 1.0))
img2 = render_items(items_sec, ang=-82, elev=12, scale=9.5, W=W1, H=H1, center=(1.0, 0.0, 46.0), cy_ratio=0.55)

# Panel 3: Side view with official optical tube (1X图纸 近红外可见光.stp)
tube_path = next(OUT.parent.parent.parent.glob('02_*光学*')).glob('*.stp')
tube_file = sorted(tube_path)[0]
# Skip expensive full-detail optical tube inside panel 3 or render at coarse defl
tube_shape = align_tube(tube_file)
items_tube = [(v, color_of(k), 1.0) for k, v in solids.items()]
items_tube += [(ffc_a, COLOR['FPC'], 1.0), (ffc_b, COLOR['FPC'], 1.0)]
items_tube += [(tube_shape, COLOR['TUBE'], 0.30)]
img3 = render_items(items_tube, ang=-10, elev=10, scale=5.0, W=W1, H=H1, center=(-2.0, 0.0, 22.0), cy_ratio=0.56)

canvas1 = Image.new('RGB', (W1 * 3, H1 + 110), '#f7f9fa')
canvas1.paste(img1, (0, 60))
canvas1.paste(img2, (W1, 60))
canvas1.paste(img3, (W1 * 2, 60))
d1 = ImageDraw.Draw(canvas1)
d1.line((W1, 20, W1, H1 + 65), fill='#d0dce2', width=2)
d1.line((W1 * 2, 20, W1 * 2, H1 + 65), fill='#d0dce2', width=2)
for i, title in enumerate([
    '01   V5.3 完整总装等轴测',
    '02   纵剖视图（Y ≥ 0 半剖）',
    '03   与 1× 同轴镜筒对接校核（0.000 mm³ 干涉）',
]):
    d1.text((i * W1 + 32, 20), title, font=font_b, fill='#122f41')

d1.text(
    (32, H1 + 72),
    '配色说明：白色=PCB1 高反白油铝基板  |  绿色=PCB3 双面 FR-4（51 过孔 1:1 换序）  |  深灰=黑色阳极氧化 7 鳍压盖（开放式 U 槽）  |  橙色=C 型同向 Type-A FFC  |  半透明蓝灰=官方镜筒',
    font=font_s,
    fill='#2c4654',
)
canvas1.save(OUT / 'V5_3_装配与剖视图.png')
canvas1.save(DELIV / 'V5_3_装配与剖视图.png')
print('Saved V5_3_装配与剖视图.png')

# ==================== 图 2：V5_3_爆炸分解图.png ====================
W2, H2 = 1600, 1180
exp_items = []
dz_map = {
    '09_rod': -58,
    '08_spring': -38,
    '02_V5_seat': -16,
    '01_PTFE': 4,
    '05_diffuser': 16,
    '04_rim': 26,
    '06_PCB1': 42,
    '07_TIM': 62,
    '03_fin_cap': 78,
    '10_PCB3': 114,
    'J1_PH2': 114,
}
for k, v in solids.items():
    if k in dz_map:
        exp_items.append((move_z(v, dz_map[k]), color_of(k), 1.0))
    elif k.startswith('D') or k in ('JA1', 'JB1'):
        exp_items.append((move_z(v, 42), color_of(k), 1.0))
    elif k in ('JA3', 'JB3'):
        exp_items.append((move_z(v, 114), color_of(k), 1.0))
    elif k.startswith('post'):
        exp_items.append((move_z(v, 96), color_of(k), 1.0))
    elif k.startswith('bolt'):
        exp_items.append((move_z(v, 134), color_of(k), 1.0))
exp_items.append((move_z(ffc_a, 78), COLOR['FPC'], 1.0))
exp_items.append((move_z(ffc_b, 78), COLOR['FPC'], 1.0))

ang_e, elev_e, sc_e = -42, 24, 5.2
ctr_e = (0.0, 0.0, 74.0)
img_exp = render_items(exp_items, ang=ang_e, elev=elev_e, scale=sc_e, W=W2, H=H2 - 110, center=ctr_e, cy_ratio=0.50)

canvas2 = Image.new('RGB', (W2, H2), '#f7f9fa')
canvas2.paste(img_exp, (0, 68))
d2 = ImageDraw.Draw(canvas2)
d2.text((40, 20), 'V5.3 七色光源模块爆炸分解与装配顺序示意图', font=font_b, fill='#122f41')

callouts = [
    ((22, 0, 114 + 74), (1100, 118), '1. 4×M2.5 螺钉 + 尼龙绝缘垫片（禁用金属平垫）'),
    ((28, 0, 114 + 71), (1100, 185), '2. PCB3 转接板（双层 1:1 换序 + J1 PH2.0-8P）'),
    ((20, 0, 96 + 62), (1100, 260), '3. 4×M2.5 六角铜柱（L = 15.0 mm）'),
    ((23, 0, 78 + 60), (1100, 355), '4. 03_fin_cap 黑色阳极氧化 7 鳍压盖（开放 U 槽）'),
    ((0, 28, 78 + 60), (1100, 445), '5. 2×C 型同向 Type-A FFC（1.0 mm 14P 0.10 mm 铜）'),
    ((18, 0, 62 + 51), (1100, 535), '6. 07_TIM 导热硅胶垫（0.2 mm，Φ35.2 mm）'),
    ((21, 0, 42 + 50), (1100, 625), '7. PCB1 高反白油铝基板（14×XP-E2 + JA1/JB1）'),
    ((18, 0, 26 + 48), (1100, 710), '8. 04_rim 压圈 + 05_diffuser 扩散片'),
    ((18, 0, 4 + 40), (1100, 795), '9. 01_PTFE 漫反射锥杯（R = 15.3 mm）'),
    ((23, 0, -16 + 38), (1100, 885), '10. 02_V5_seat 铝机座（22.5 mm 槽 + 0.4 mm 避铜）'),
    ((6, 0, -38 + 31), (1100, 965), '11. 08_spring 波形弹簧 + 09_rod 六角石英匀光棒'),
]
for pt3d, (tx, ty), txt in callouts:
    px, py = project_pt(pt3d, ang_e, elev_e, sc_e, W2, H2 - 110, center=ctr_e, cy_ratio=0.50)
    py += 68
    d2.line((px, py, tx - 14, ty + 12), fill='#4f6d7d', width=2)
    d2.ellipse((px - 4, py - 4, px + 4, py + 4), fill='#d9534f')
    d2.text((tx, ty), txt, font=font_m, fill='#122f41')

d2.text(
    (40, H2 - 42),
    '装配提示：先在机座外把 2 根 FFC 排线插紧到 PCB1 下方 JA1/JB1，再落入 02_V5_seat（可加垫 0.15 mm Kapton 绝缘环），合上导热垫与 03_fin_cap，最后固定 PCB3 并插紧 JA3/JB3。',
    font=font_s,
    fill='#2c4654',
)
canvas2.save(OUT / 'V5_3_爆炸分解图.png')
canvas2.save(DELIV / 'V5_3_爆炸分解图.png')
print('Saved V5_3_爆炸分解图.png')
