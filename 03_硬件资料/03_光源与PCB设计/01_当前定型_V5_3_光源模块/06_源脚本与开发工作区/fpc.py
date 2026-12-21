# -*- coding: utf-8 -*-
"""
V5.2 C 型折返同向 Type-A FFC (15.0 × 0.30 mm, R=3.8 mm) 3D 包络与零干涉验算
"""
from cad import *

A = {k: o for k, o in solids.items()}


def elbow(z, top):
    def tube(r):
        return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-7.5, 24.5, z), gp_Dir(1, 0, 0)), r, 15.0).Shape()
    return inter(diff(tube(3.95), tube(3.65)), box(-8.0, 24.5, z if top else z - 5.0, 16.0, 5.0, 5.0))


# C 型折返同向 0.10 mm 铜加厚 FFC (总绝缘厚 0.30 mm, 宽 15.0 mm, 外缘 Y = ±28.45 mm -> 总跨度 56.9 mm)
strip = box(-7.5, 21.8, 48.05, 15.0, 2.7, 0.30)
for obj in [
    elbow(52.00, False),
    box(-7.5, 28.15, 52.00, 15.0, 0.30, 16.80),
    elbow(68.80, True),
    box(-7.5, 21.8, 72.45, 15.0, 2.7, 0.30),
]:
    strip = add(strip, obj)

A['FPC_B'] = strip
A['FPC_A'] = rot(strip, 180)

# 验证 C 型 FFC 与全部实体及两套镜筒零碰撞
fpc_fails = []
for name in ('FPC_A', 'FPC_B'):
    for k, p in A.items():
        if name != k and k not in ('JA1', 'JB1', 'JA3', 'JB3'):
            v = abs(vol(inter(A[name], p)))
            if v > 0.0001:
                fpc_fails.append((name, k, round(v, 4)))
    for f in next(out.parent.parent.parent.glob('02_*光学*')).glob('*.stp'):
        v = abs(vol(inter(align(f), A[name])))
        if v > 0.0001:
            fpc_fails.append((name, f.name, round(v, 4)))

save('FPC_V5_3_envelope', compound(A.values()), len(A))
msg = (
    f"V5.3 Type-A FFC envelope: 15.0 x 0.30 mm, R_bend=3.80 mm, "
    f"outer Y = +/-28.45 mm (total span 56.90 mm vs old JST 80.0 mm, -28.9%). "
    f"Interference fails = {len(fpc_fails)} {fpc_fails}"
)
(folder / 'FPC_check.txt').write_text(msg, encoding='utf8')
print(msg)
