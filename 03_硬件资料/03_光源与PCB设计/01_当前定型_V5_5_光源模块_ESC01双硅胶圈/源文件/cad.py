"""V5.5 sandwich: nominal dimensions (mm), connector envelope incl. cable slot."""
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
        'seat=diff(seat,box(-11.5,18.08,44.5,23.0,12.6,8));seat=diff(seat,box(-11.5,-30.68,44.5,23.0,12.6,8))'
    )
)
# P1 修复: 02_V5_seat 在 PCB1 正面外圈走线区 (R=18.15..22.7) 下沉 0.40 mm 避铜, 仅保留 4 处 Ø3.9 mm 安装凸台
seat = diff(seat, ring(22.7, 18.15, 49.10, 49.60))
for _hx, _hy in holes:
    seat = add(seat, cyl(1.95, 49.00, 49.50, _hx, _hy))
seat = drill(seat, 1.025, 39.5, 52.0)
seat = diff(seat, box(-11.5, 18.08, 44.5, 23.0, 12.6, 8))
seat = diff(seat, box(-11.5, -30.68, 44.5, 23.0, 12.6, 8))


def blank(z, h, top):
    p = inter(cyl(22.5, z, z + h), box(-26, -35, z - 1, 70, 70, h + 2))
    if not top: p=inter(p,box(-19.5,-19.5,z-1,39,39,h+2))
    TAB_Y_OUT=EDGE[3 if top else 1]
    for sg in (1, -1):
        p = add(p, box(-TAB_HALF_W, 19.0 if sg == 1 else -TAB_Y_OUT, z, 2 * TAB_HALF_W, TAB_Y_OUT - 19.0, h))
    if top:
        p = diff(add(p, box(18.0, -11.0, z, 11.5, 22.0, h)), cyl(12.5, z - 1, z + h + 1))
    return drill(p, 1.4, z - 1, z + h + 1)


pcb = blank(49.5, 1.0, False)
upper = blank(70.0, 1.6, True)
cup, cap, rim, film, pad, rod = [load(next(lib.glob('%02d_*.step' % i))) for i in [1, 3, 4, 5, 7, 9]]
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

# Original two radial silicone rings ID6 x CS1.5, independent axial PTFE cushion.
from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
def torus_at(z,R,r):
    return BRepPrimAPI_MakeTorus(gp_Ax2(gp_Pnt(0,0,z),gp_Dir(0,0,1)),R,r).Shape()
grips=[]
save('15_spare_free_ID6_CS1p5',torus_at(0,3.75,.75))
for z in (-5.9,29.4):
    raw=torus_at(z,3.75,.75)
    # Installed envelope with six corner reliefs. Approximation only, no rubber FEA.
    if not grips:
        lo,hi=.735,.790
        for _ in range(12):
            r=(lo+hi)/2
            if vol(diff(torus_at(z,4.6-r,r),rod))<vol(raw):lo=r
            else:hi=r
        info('approx. grip section radius mm',r)
    grip=diff(torus_at(z,4.6-r,r),rod)
    assert abs(vol(grip)-vol(raw))<.005
    info('O-ring Z',z,'free volume',vol(raw),'free corner interference mm3',vol(inter(raw,rod)),'installed envelope mm3',vol(grip))
    grips.append(grip)
info('rod-cup gap',33.55-33.2)
solids = {
    '01_PTFE': cup,
    '02_V5_seat': seat,
    '03_fin_cap': cap,
    '04_rim': rim,
    '05_diffuser': film,
    '06_PCB1': pcb,
    '07_TIM': pad,
    '08_axial_silicone_compressed': ring(7,4.5,30.3,31.5),
    '13_lower_silicone_oring': grips[0],
    '14_upper_silicone_oring': grips[1],
    '09_rod': rod,
    '10_PCB3': upper,
}
for k, obj in solids.items():
    save(k, obj)

solids['J1_PH2'] = box(19.25, -10.25, 71.6, 9.6, 20.5, 7.0)

LED_H=2.0
for i,l in enumerate(leds):
    solids[l[0]]=rot(box(R-1.725,-1.725,49.5-LED_H,3.45,3.45,LED_H),-i*180/7)
for j,(x,y) in enumerate(holes):
    solids['post%d'%j]=diff(cyl(2.5,55,70,x,y),cyl(1.4,54,71,x,y))
    solids['washer%d'%j]=diff(cyl(2.5,71.6,72.1,x,y),cyl(1.4,71,73,x,y))
    # Through screw from shell counterbore into tapped aluminium; model thread engagement at minor diameter.
    solids['M2.5x35_%d'%j]=add(add(cyl(1.025,44.2,49.6,x,y),cyl(1.25,49.5,79.3,x,y)),cyl(2.25,79.2,81.7,x,y))

from shroud import build_shroud
import sys
shell=build_shroud(sys.modules[__name__])
solids['11_shroud']=shell
save('11_shroud',shell)
# Insertion depth 3 mm provisional; 0.3 mm stiffened-end thickness used for full cable envelope.
z1,z3=48.60,72.50
a,b=ROW[1]+3.40,ROW[3]+3.40
for n,z,start in [(1,z1,a),(3,z3,b)]:
    body=box(-10.5,start-3.8,47.05 if n==1 else 71.6,21.,6.8,2.45)
    slot=box(-7.575,start-.05,z-.18,15.15,3.2,.36)
    jack=diff(body,slot)
    solids['JA'+str(n)]=rot(jack,180)
    solids['JB'+str(n)]=jack
rad=3.5
length=40.
yt=(length+a+b-(z3-z1)-(math.pi-2)*rad)/2
def elbow(z,top):
    def tube(r):
        return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-7.5,yt,z),gp_Dir(1,0,0)),r,15.0).Shape()
    return inter(diff(tube(rad+.15),tube(rad-.15)),box(-8,yt,z if top else z-5,16,5,5))
strip=box(-7.5,a,z1-.15,15.0,yt-a,.3)
for obj in [elbow(z1+rad,False),box(-7.5,yt+rad-.15,z1+rad,15.0,.30,z3-z1-2*rad),elbow(z3-rad,True),box(-7.5,b,z3-.15,15.0,yt-b,.30)]:
    strip=add(strip,obj)
solids['FFC_A']=rot(strip,180)
solids['FFC_B']=strip
save('12_FFC40',strip)
info('FFC width 15.0 length',length,'R',rad,'Youter',yt+rad+.15)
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
info('FFC-shell',dist(shell,strip),'FFC-cap',dist(cap,strip),'JA1-seat',dist(seat,solids['JA1']))
save('00_V5_5_assembly', compound(solids.values()), len(solids))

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

assert not bad and not any('overlap' in line and float(line.split()[-1])>1e-4 for line in log)
