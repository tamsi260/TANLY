from pathlib import Path
import sys,csv,math
from math import *
sys.path.insert(0,str(Path.home()/'AppData/Local/Temp/tb_cad_fast1220'))
out=Path(__file__).resolve().parent
ref=out.parent.parent/'源文件/CAD'
holes=[(20.35*cos(radians(a)),20.35*sin(radians(a))) for a in [45,135,225,315]]
leds=list(csv.reader(open(out.parent.parent/'贴片位置.csv',encoding='utf-8-sig')))[1:15]
leds=sorted([[s[1]] for s in leds],key=lambda s: ['D13','D8','D1','D10','D3','D12','D5','D14','D7','D2','D9','D4','D11','D6'].index(s[0]))
R=12.5
ROW={1:20.45,3:20.45}
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Ax1,gp_Trsf,gp_Vec
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCone
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse,BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Builder
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopoDS import TopoDS_Compound
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
import os
folder=out/'CAD';folder.mkdir(exist_ok=True)
os.chdir(folder)
log=[]
def info(*args):
    print(*args,flush=True);log.append(' '.join(map(str,args)))
def load(f):
    r=STEPControl_Reader();assert r.ReadFile(str(f))==IFSelect_RetDone
    r.TransferRoots();return r.OneShape()
def solidcount(shape):
    it=TopExp_Explorer(shape,TopAbs_SOLID);n=0
    while it.More():n+=1;it.Next()
    return n
def vol(obj):
    prop=GProp_GProps();BRepGProp.VolumeProperties_s(obj,prop);return prop.Mass()
def save(name,obj,n=1):
    assert BRepCheck_Analyzer(obj).IsValid(),name
    assert solidcount(obj)==n,(name,solidcount(obj))
    writer=STEPControl_Writer();writer.Transfer(obj,STEPControl_AsIs)
    assert writer.Write(name+'.step')==IFSelect_RetDone
    read=load(name+'.step')
    assert solidcount(read)==n and BRepCheck_Analyzer(read).IsValid(),name
    assert abs(vol(obj)-vol(read))<.02,name
    info(name,'solids',n,'volume_mm3',round(vol(read),3))
def box(x,y,z,dx,dy,dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),dx,dy,dz).Shape()
def cyl(r,low,hi,x=0,y=0):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,low),gp_Dir(0,0,1)),r,hi-low).Shape()
def diff(a,b):return BRepAlgoAPI_Cut(a,b).Shape()
def add(a,b):return BRepAlgoAPI_Fuse(a,b).Shape()
def inter(a,b):return BRepAlgoAPI_Common(a,b).Shape()
def ring(ro,ri,z,Z):return diff(cyl(ro,z,Z),cyl(ri,z-1,Z+1))
def move(a,z):
    tr=gp_Trsf();tr.SetTranslation(gp_Vec(0,0,z))
    return BRepBuilderAPI_Transform(a,tr,True).Shape()
def rot(a,t):
    tr=gp_Trsf();tr.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,0,1)),radians(t))
    return BRepBuilderAPI_Transform(a,tr,True).Shape()
def compound(solids):
    c=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(c)
    for a in solids:b.Add(c,a)
    return c
def drill(obj,r,lo,hi):
    for x,y in holes:obj=diff(obj,cyl(r,lo,hi,x,y))
    return obj
def get(i): return load(next(ref.glob('%02d_*.step'%i)))
pcb,upper,cap,pad,rod,seat=[get(i) for i in (6,10,3,7,9,2)]
# Sleeve around 30 mm barrel, nose inside 14.2 mm recess
seat=diff(seat,ring(15.25,6.85,-13,0))
# Retaining lips at both rod groove mouths
seat=diff(seat,cyl(3.85,-8,33))
seat=diff(seat,cyl(4.65,-7,-4.05))
seat=add(seat,ring(5.30,3.85,-6.8,-6.0))
seat=diff(seat,cyl(4.65,28.35,31))
seat=diff(seat,cyl(7.4,30.3,34))
seat=add(seat,ring(5.05,3.85,30.3,31.10))
# pilot before final drilling, no thread printed
for x,y in holes:
 seat=add(seat,cyl(1.19,39.50,49.5,x,y))
 seat=diff(seat,cyl(.90,39.50,50,x,y))
 seat=diff(seat,BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(x,y,49.05),gp_Dir(0,0,1)),.90,1.45,.55).Shape())
# Original three radial barrel clamp holes are 2.5 mm, finish ream/tap M3 after print.
cup=add(cyl(7,31.5,33.6),cyl(17.8,33.5,46.5))
cup=diff(cup,cyl(3.90,30,33.55))
taper=BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0,0,33.55),gp_Dir(0,0,1)),3,15.3,8.95).Shape()
cup=diff(cup,taper);cup=diff(cup,cyl(15.3,42.5,48));cup=diff(cup,cyl(16.2,46.1,48))
rim=ring(17.8,15.3,46.5,49.5)
film=cyl(15.85,46.10,46.30)
# Save pilots for print, finished drilled holes for assembly
save('02_print_pilots',seat)
seat=drill(seat,1.025,39.5,50)
# nominal assembled silicone washer, incompressible rectangular approximation
axial=ring(6.90625,5.34375,30.3,31.5)
assert abs(vol(axial)-vol(ring(6.75,5.5,0,1.5)))<1e-5
# Original two radial silicone rings ID6 x CS1.5, independent axial PTFE cushion.
from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
def torus_at(z,R,r):
    return BRepPrimAPI_MakeTorus(gp_Ax2(gp_Pnt(0,0,z),gp_Dir(0,0,1)),R,r).Shape()
grips=[]
save('15_spare_free_ID6_CS1p5',torus_at(0,3.75,.75))
for z in (-5.025,29.325):
    raw=torus_at(z,3.75,.75)
    # Installed envelope with six corner reliefs. Approximation only, no rubber FEA.
    if not grips:
        lo,hi=.705,.790
        for _ in range(12):
            r=(lo+hi)/2
            if vol(diff(torus_at(z,4.65-r,r),rod))<vol(raw):lo=r
            else:hi=r
        info('approx. grip section radius mm',r)
    grip=diff(torus_at(z,4.65-r,r),rod)
    assert abs(vol(grip)-vol(raw))<.005
    info('O-ring Z',z,'free volume',vol(raw),'free corner interference mm3',vol(inter(raw,rod)),'installed envelope mm3',vol(grip))
    grips.append(grip)
info('rod-cup gap',33.55-33.2)
solids = {
    '01_cup': cup,
    '02_V5_seat': seat,
    '03_fin_cap': cap,
    '04_rim': rim,
    '05_diffuser': film,
    '06_PCB1': pcb,
    '07_TIM': pad,
    '08_axial_silicone_compressed': axial,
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
    # Through screw from shell counterbore into tapped print; model thread engagement at minor diameter.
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
save('00_V5_5_R2_assembly', compound(solids.values()), len(solids))

for f in sorted(next(out.parents[3].glob('02_*光学*')).glob('*.stp')):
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
