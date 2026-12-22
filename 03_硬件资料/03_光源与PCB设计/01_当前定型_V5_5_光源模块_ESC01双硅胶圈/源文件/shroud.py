from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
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


def build_shroud(model):
    global cad
    cad=model
    # 1. 外轮廓
    body = cad.cyl(26.20, 46.50, 80.00)
    cham_top = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 80.00), gp_Dir(0, 0, 1)), 26.20, 24.20, 2.00).Shape()
    shroud = cad.add(body, cham_top)

    # ±Y 圆角 FFC 护耳
    pod_main = rounded_box(-14.2, -36.6, 46.50, 28.4, 73.2, 33.50, 3.00)
    pod_cap = rounded_box(-13.2, -35.6, 80.00, 26.4, 71.2, 2.00, 2.40)
    shroud = cad.add(shroud, cad.add(pod_main, pod_cap))

    # +X J1 PH2.0-8P 内嵌护罩 (Z=67.5..80.0 + 顶倒角帽)
    hood_main = rounded_box(0.0, -13.20, 67.50, 31.60, 26.40, 12.50, 2.50)
    hood_cap = rounded_box(0.0, -12.00, 80.00, 30.40, 24.00, 2.00, 2.00)
    hood_bot = rounded_box(0.0, -12.60, 64.50, 28.00, 25.20, 3.00, 2.50)
    shroud = cad.add(shroud, cad.add(cad.add(hood_main, hood_cap), hood_bot))

    # 2. 内部空腔 (零接触配合)
    shroud = cad.diff(shroud, cad.cyl(24.00, 46.00, 79.40))
    shroud = cad.diff(shroud, cad.box(-12.0, -34.6, 46.00, 24., 69.2, 33.40))
    shroud = cad.diff(shroud, cad.box(16.00, -11.40, 45.00, 18.00, 22.80, 34.40))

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


