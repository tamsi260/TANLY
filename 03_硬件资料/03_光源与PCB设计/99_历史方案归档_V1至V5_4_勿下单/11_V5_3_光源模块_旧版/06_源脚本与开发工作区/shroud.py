# -*- coding: utf-8 -*-
"""
V5.3 可选美观防护上壳生成与干涉验算脚本 (shroud.py)
- 零件: 11_V5_3_shroud (建议 SLA 哑光黑/钛灰树脂 或 FDM PETG 倒置无支撑打印)
- 零改动兼容 PCB1 / PCB3 / 02_V5_seat / 03_fin_cap / C 型 FFC
- 特征:
  1. 主筒外径 R=26.20 mm (Z=46.50..80.00) + 2.0 mm 45° 顶倒角 (Z=80.00..82.00)
  2. ±Y 圆角 FFC 护耳 (X∈[-13.4, +13.4], Y∈[-31.6, +31.6], R_fillet=3.0 mm)
  3. +X 内嵌 J1 PH2.0-8P 接插护罩 (Z=67.50..82.00, 底部 45° 自支撑斜面)
  4. 4 处 M2.5 共孔沉头安装柱 (孔径 Ø2.90, 沉孔 Ø5.30, 下端距 PCB3 留 0.50 mm 尼龙垫片位)
  5. ±X 侧进风百叶窗 (对齐 03_fin_cap 6 道鳍片风道) + 顶面 Φ23.6 mm 格栅出风口
"""
import shutil
from pathlib import Path
import cad
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

OUT = Path(__file__).resolve().parent
CAD_DIR = OUT / 'CAD'
DELIV = OUT / 'V5_3_交付'
DELIV.mkdir(exist_ok=True)


def rounded_box(x0, y0, z0, dx, dy, dz, r):
    """XY 平面四角圆角长方体 (r <= min(dx, dy)/2)."""
    s = cad.add(
        cad.box(x0 + r, y0, z0, dx - 2 * r, dy, dz),
        cad.box(x0, y0 + r, z0, dx, dy - 2 * r, dz),
    )
    for cx in (x0 + r, x0 + dx - r):
        for cy in (y0 + r, y0 + dy - r):
            s = cad.add(s, cad.cyl(r, z0, z0 + dz, cx, cy))
    return s


def elbow(z, top):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    def tube(r):
        return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-7.5, 24.5, z), gp_Dir(1, 0, 0)), r, 15.0).Shape()
    return cad.inter(cad.diff(tube(3.95), tube(3.65)), cad.box(-8.0, 24.5, z if top else z - 5.0, 16.0, 5.0, 5.0))


def build_shroud():
    # 1. 外轮廓
    body = cad.cyl(26.20, 46.50, 80.00)
    cham_top = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 80.00), gp_Dir(0, 0, 1)), 26.20, 24.20, 2.00).Shape()
    shroud = cad.add(body, cham_top)

    # ±Y 圆角 FFC 护耳
    pod_main = rounded_box(-13.40, -31.60, 46.50, 26.80, 63.20, 33.50, 3.00)
    pod_cap = rounded_box(-12.20, -30.40, 80.00, 24.40, 60.80, 2.00, 2.40)
    shroud = cad.add(shroud, cad.add(pod_main, pod_cap))

    # +X J1 PH2.0-8P 内嵌护罩 (Z=67.5..80.0 + 顶倒角帽)
    hood_main = rounded_box(0.0, -13.20, 67.50, 31.60, 26.40, 12.50, 2.50)
    hood_cap = rounded_box(0.0, -12.00, 80.00, 30.40, 24.00, 2.00, 2.00)
    hood_bot = rounded_box(0.0, -12.60, 64.50, 28.00, 25.20, 3.00, 2.50)
    shroud = cad.add(shroud, cad.add(cad.add(hood_main, hood_cap), hood_bot))

    # 2. 内部空腔 (零接触配合)
    shroud = cad.diff(shroud, cad.cyl(24.00, 46.00, 79.40))
    shroud = cad.diff(shroud, cad.box(-11.40, -29.60, 46.00, 22.80, 59.20, 33.40))
    shroud = cad.diff(shroud, cad.box(16.00, -11.40, 69.20, 18.00, 22.80, 10.20))

    # 3. 4 处内部 M2.5 共孔沉头安装柱 (下端 Z=72.10, 留 0.50 mm 给尼龙绝缘垫片)
    for hx, hy in cad.holes:
        shroud = cad.add(shroud, cad.cyl(2.50, 72.10, 74.50, hx, hy))
        shroud = cad.add(shroud, cad.cyl(3.30, 74.50, 79.60, hx, hy))
    for hx, hy in cad.holes:
        shroud = cad.diff(shroud, cad.cyl(1.45, 71.50, 82.50, hx, hy))
        shroud = cad.diff(shroud, cad.cyl(2.65, 79.20, 82.50, hx, hy))

    # 4. 散热风道 (烟囱效应)
    # -X 侧 6 道进风百叶 (对齐 03_fin_cap 鳍片风道)
    for cy in (-16.0, -9.6, -3.2, 3.2, 9.6, 16.0):
        shroud = cad.diff(shroud, cad.box(-28.0, cy - 1.80, 54.0, 10.0, 3.60, 13.5))
    # +X 侧进风百叶 (避开 J1 护罩下沿 Z=64.5)
    for cy in (-16.0, -9.6, -3.2, 3.2, 9.6, 16.0):
        z_hi = 13.5 if abs(cy) > 13.5 else 9.0
        shroud = cad.diff(shroud, cad.box(18.0, cy - 1.80, 54.0, 10.0, 3.60, z_hi))
    # 顶面中央 Φ23.6 mm 格栅出风口
    for cy in (-8.4, -4.2, 0.0, 4.2, 8.4):
        shroud = cad.diff(shroud, cad.inter(cad.cyl(11.8, 78.5, 83.0), cad.box(-13.0, cy - 1.30, 78.5, 26.0, 2.60, 4.5)))

    return shroud


def main():
    shroud = build_shroud()
    cad.save('11_V5_3_shroud', shroud, 1)
    v_mm3 = cad.vol(shroud)
    log = [f'11_V5_3_shroud solids=1 volume={v_mm3:.1f} mm3 (~{v_mm3 * 1.25e-3:.1f} g PETG/resin)']
    print(log[-1])

    # Build C-loop FFCs for interference check
    strip = cad.box(-7.5, 21.8, 48.05, 15.0, 2.7, 0.30)
    for obj in [
        elbow(52.00, False),
        cad.box(-7.5, 28.15, 52.00, 15.0, 0.30, 16.80),
        elbow(68.80, True),
        cad.box(-7.5, 21.8, 72.45, 15.0, 2.7, 0.30),
    ]:
        strip = cad.add(strip, obj)
    ffc_b = strip
    ffc_a = cad.rot(strip, 180)

    # Check collisions vs all internal parts (note: with shroud installed, use longer M2.5x12 bolts seated in Z=79.2..81.7)
    bad = []
    for k, o in cad.solids.items():
        if k.startswith('bolt'):
            continue
        ov = abs(cad.vol(cad.inter(shroud, o)))
        if ov > 0.0001:
            bad.append((k, round(ov, 4)))
    for name, o in (('FPC_A', ffc_a), ('FPC_B', ffc_b)):
        ov = abs(cad.vol(cad.inter(shroud, o)))
        if ov > 0.0001:
            bad.append((name, round(ov, 4)))
    log.append(f'Internal + FFC interference fails = {len(bad)} {bad}')
    print(log[-1])
    assert not bad, f'Shroud collided with internal parts: {bad}'

    # Check optical tube clearance across full 0..40 mm lift stroke
    for f in sorted(next(OUT.parent.parent.parent.glob('02_*光学*')).glob('*.stp')):
        tube = cad.align(f)
        min_d = BRepExtrema_DistShapeShape(tube, shroud)
        assert min_d.IsDone()
        ovs = []
        for dz in (0, 2, 7, 12, 20, 40):
            ov = abs(cad.vol(cad.inter(tube, cad.move(shroud, dz))))
            ovs.append((dz, round(ov, 6)))
            assert ov <= 0.0001, f'Shroud hit {f.name} at lift {dz}: {ov}'
        msg = f'{f.name}: min_dist={min_d.Value():.4f} mm, lift_overlaps={ovs}'
        log.append(msg)
        print(msg)

    # Save combined STEP assembly with shroud
    all_parts = [v for k, v in cad.solids.items() if not k.startswith('bolt')]
    all_parts += [ffc_a, ffc_b, shroud]
    for hx, hy in cad.holes:
        # Longer M2.5 flush socket-head bolts seated in shroud counterbores (Z=79.2..81.7)
        b_long = cad.add(cad.cyl(1.25, 49.5, 79.3, hx, hy), cad.cyl(2.25, 79.2, 81.7, hx, hy))
        all_parts.append(b_long)
    cad.save('00_V5_3_with_shroud', cad.compound(all_parts), len(all_parts))

    (CAD_DIR / 'shroud_check.txt').write_text('\n'.join(log), encoding='utf8')
    for fname in ('11_V5_3_shroud.step', '00_V5_3_with_shroud.step'):
        shutil.copy2(CAD_DIR / fname, DELIV / fname)
    print('Shroud verification PASSED and copied to V5_3_交付/')


if __name__ == '__main__':
    main()
