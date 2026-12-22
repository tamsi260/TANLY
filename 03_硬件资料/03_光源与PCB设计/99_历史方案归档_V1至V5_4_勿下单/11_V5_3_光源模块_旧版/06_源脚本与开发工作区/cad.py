# -*- coding: utf-8 -*-
"""
V5.3 机械与 3D 装配体脚本 (cad.py)
- 02_V5_seat: 两侧插口槽放宽至 22.5 mm; 新增 0.40 mm 避铜环形让位槽 (保留 4 处 Ø3.9 mm 安装凸台)
- 03_fin_cap: 7 片宽间隙被动鳍片 (pitch=6.4 mm, 厚 1.6 mm, 槽宽 4.8 mm, 黑色阳极氧化铝)
              4 处封闭沉孔改为开放式径向 U 型避让槽 (r=2.90 mm); ±2 鳍片干净截断至 X=±10.8 mm
- 06_PCB1 / 10_PCB3: 板舌 21.5 × ±24.5 mm; 纯被动散热, 无风扇安装孔
- XP-E2 LED: 按 CLD-DS56 Rev 17 最严高度 2.40 mm (PC Amber) 建模
- JA/JB: 1.0 mm 14P 1A 卧贴下接 ZIF FPC 连接器 (19.6 × 5.2 × 2.6 mm)
"""
from layout import *
out = Path(__file__).resolve().parent
_arch = out.parent.parent / '99_历史方案归档_V1至V4E_勿下单'
old = next(_arch.glob('09_V4D*'))
lib = next(_arch.glob('10_V4E*')) / 'CAD'
source = next(out.parent.parent.glob('04_*6x50*/01_*'))
code = (old / 'build_cad.py').read_text(encoding='utf-8-sig')
exec(code[code.index('from OCP.gp'):code.index('# Cut the existing')])
code = code.replace('29.2', '23.6').replace('23.1,33.2', '18.15,33.2').replace('28.2', '22.7').replace('22.95,33.5', '18.0,33.5').replace('ring(22.95,', 'ring(18.0,')
exec(
    code[code.index('# Cut the existing'):code.index('# Lower diffuser')]
    .replace(
        'seat=diff(seat,box(24.1,-12,40,12,24,12))',
        'seat=diff(seat,box(-11.25,18.75,44.5,22.5,12.6,8));seat=diff(seat,box(-11.25,-31.35,44.5,22.5,12.6,8))'
    )
)
# P1 修复: 02_V5_seat 在 PCB1 正面外圈走线区 (R=18.15..22.7) 下沉 0.40 mm 避铜, 仅保留 4 处 Ø3.9 mm 安装凸台
seat = diff(seat, ring(22.7, 18.15, 49.10, 49.60))
for _hx, _hy in holes:
    seat = add(seat, cyl(1.95, 49.00, 49.50, _hx, _hy))
seat = drill(seat, 1.025, 39.5, 52.0)
seat = diff(seat, box(-11.25, 18.75, 44.5, 22.5, 12.6, 8))
seat = diff(seat, box(-11.25, -31.35, 44.5, 22.5, 12.6, 8))


def blank(z, h, top):
    p = inter(cyl(22.5, z, z + h), box(-26, -35, z - 1, 70, 70, h + 2))
    for sg in (1, -1):
        p = add(p, box(-TAB_HALF_W, 19.0 if sg == 1 else -TAB_Y_OUT, z, 2 * TAB_HALF_W, TAB_Y_OUT - 19.0, h))
    if top:
        p = diff(add(p, box(18.0, -11.0, z, 11.5, 22.0, h)), cyl(12.5, z - 1, z + h + 1))
    return drill(p, 1.4, z - 1, z + h + 1)


pcb = blank(49.5, 1.0, False)
upper = blank(70.0, 1.6, True)
cup, cap, rim, film, pad, spring, rod = [load(next(lib.glob('%02d_*.step' % i))) for i in [1, 3, 4, 5, 7, 8, 9]]
pad = cyl(17.6, 50.5, 50.7)

# 03_fin_cap: 7 片宽间隙被动鳍片 (pitch=6.4 mm, fin=1.6 mm, channel gap=4.8 mm)
# P1 修复: ±2 鳍片截断至 X=±10.8 mm 消除斜切残片; 4 处沉孔改为开放式径向 U 型避让槽 (r=2.90 mm) 消除 0.10 mm 薄壁
cap = cyl(23.6, 50.7, 55.0)
for x, y in holes:
    cap = add(cap, cyl(2.15, 50.5, 50.8, x, y))
for i in range(-3, 4):
    if abs(i) == 2:
        fin_box = box(-10.8, i * 6.4 - 0.8, 54.9, 21.6, 1.6, 12.1)
    else:
        fin_box = box(-25.0, i * 6.4 - 0.8, 54.9, 50.0, 1.6, 12.1)
    cap = add(cap, inter(cyl(23.6, 54.9, 67.0), fin_box))
cap = drill(cap, 1.4, 50.0, 56.0)
for _k, _ang in enumerate([45, 135, 225, 315]):
    _hx, _hy = holes[_k]
    _slot = add(cyl(2.90, 55.0, 68.0, _hx, _hy), rot(box(20.35, -2.90, 55.0, 6.0, 5.80, 13.0), _ang))
    cap = diff(cap, _slot)

exec(code[code.index('# Lower diffuser'):code.index('pcb=drill')].replace('19.0', '15.3').replace('19.7', '16.0').replace('19.55', '15.85'))

solids = {
    '01_PTFE': cup,
    '02_V5_seat': seat,
    '03_fin_cap': cap,
    '04_rim': rim,
    '05_diffuser': film,
    '06_PCB1': pcb,
    '07_TIM': pad,
    '08_spring': spring,
    '09_rod': rod,
    '10_PCB3': upper,
}
for k, obj in solids.items():
    save(k, obj)

solids['J1_PH2'] = box(19.25, -10.25, 71.6, 9.6, 20.5, 7.0)

# XP-E2 LED 3D 包络: 3.45 × 3.45 × 2.40 mm (PC Amber 最严高度)
LED_H = 2.40
for i, l in enumerate(leds):
    solids[l[0]] = rot(box(R - 1.725, -1.725, 49.5 - LED_H, 3.45, 3.45, LED_H), -i * 180.0 / 7.0)

for j, (x, y) in enumerate(holes):
    solids['post%d' % j] = diff(cyl(2.5, 55.0, 70.0, x, y), cyl(1.4, 54.0, 71.0, x, y))
    solids['bolt%d' % j] = add(add(cyl(1.025, 43.6, 49.6, x, y), cyl(1.25, 49.5, 71.7, x, y)), cyl(2.35, 71.6, 74.1, x, y))

# 1.0 mm 14P 1A 卧贴下接 ZIF FPC 连接器外形 (19.6 × 5.2 × 2.6 mm, 位于 Y = ±19.3..±24.5 mm)
for sgn, name in [(1, 'JB'), (-1, 'JA')]:
    y0 = 19.3 if sgn > 0 else -24.5
    solids[name + '1'] = box(-9.8, y0, 49.5 - 2.6, 19.6, 5.2, 2.6)
    solids[name + '3'] = box(-9.8, y0, 71.6, 19.6, 5.2, 2.6)

# geometric interference check
from OCP.BRepExtrema import BRepExtrema_DistShapeShape


def dist(x, y):
    d = BRepExtrema_DistShapeShape(x, y)
    assert d.IsDone()
    return d.Value()


def align(f):
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), radians(180))
    tr.SetTranslationPart(gp_Vec(-49.9, 0, -68.6))
    return BRepBuilderAPI_Transform(load(f), tr, True).Shape()


from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib


def bound(o):
    b = Bnd_Box()
    BRepBndLib.Add_s(o, b)
    return b


bounds = {k: bound(v) for k, v in solids.items()}
checks = []
bad = []
for i, (k, o) in enumerate(solids.items()):
    for m, p in list(solids.items())[:i]:
        if bounds[k].IsOut(bounds[m]):
            V = 0
        else:
            V = abs(vol(inter(o, p)))
        checks.append([k, m, V])
        if V > 0.0001:
            bad.append(checks[-1])
            info('collision', k, m, V)

info('pairs', len(checks), 'fail', len(bad))
with open(folder / 'pairs.csv', 'w', newline='') as f:
    csv.writer(f).writerows([['A', 'B', 'mm3']] + checks)

info(
    'fin-PCB3 gap', round(dist(cap, upper), 4),
    'fin-post', round(dist(cap, solids['post0']), 4),
    'led-rim', round(min(dist(rim, solids[l[0]]) for l in leds), 4),
    'led-diffuser', round(min(dist(film, solids[l[0]]) for l in leds), 4),
)
save('00_V5_3_assembly', compound(solids.values()), len(solids))

for f in sorted(next(out.parent.parent.parent.glob('02_*光学*')).glob('*.stp')):
    tube = align(f)
    info(f.name)
    extra = [v for k, v in solids.items() if k not in ['02_V5_seat', '09_rod']]
    for dz in (0, 2, 7, 12, 20, 40):
        ov = sum(abs(vol(inter(tube, move(obj, dz)))) for obj in (seat, rod, *extra) if not bound(tube).IsOut(bound(move(obj, dz))))
        info('lift', dz, 'overlap', round(ov, 6))
    info('tube gaps rod / PCB3 / JA3 / JB3', *[round(dist(tube, solids[k]), 4) for k in ('09_rod', '10_PCB3', 'JA3', 'JB3')])

(folder / 'check.txt').write_text('\n'.join(log), encoding='utf8')
print('\n'.join(log))
