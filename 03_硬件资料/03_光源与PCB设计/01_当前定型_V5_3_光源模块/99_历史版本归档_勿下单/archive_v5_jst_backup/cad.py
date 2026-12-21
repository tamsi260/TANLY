from layout import *
out=Path(__file__).resolve().parent
old=next(out.parent.glob('09_V4D*'));lib=next(out.parent.glob('10_V4E*'))/'CAD'
source=next(out.parent.glob('03_*6x50*/01_*'))
code=(old/'build_cad.py').read_text(encoding='utf-8-sig')
exec(code[code.index('from OCP.gp'):code.index('# Cut the existing')])
code=code.replace('29.2','23.6').replace('23.1,33.2','18.15,33.2').replace('28.2','22.7').replace('22.95,33.5','18.0,33.5').replace('ring(22.95,','ring(18.0,')
exec(code[code.index('# Cut the existing'):code.index('# Lower diffuser')].replace('seat=diff(seat,box(24.1,-12,40,12,24,12))','seat=diff(seat,box(-10.05,19.35,44.5,20.1,12,8));seat=diff(seat,box(-10.05,-31.35,44.5,20.1,12,8))'))
def blank(z,h,top):
 p=inter(cyl(22.5,z,z+h),box(-26,-35,z-1,70,70,h+2))
 for sg in (1,-1):
  x,w=(0,9.5)
  p=add(p,box(x-w,19 if sg==1 else -26,z,2*w,7,h))
 if top:p=diff(add(p,box(18,-11,z,11.5,22,h)),cyl(12.5,z-1,z+h+1))
 return drill(p,1.4,z-1,z+h+1)
pcb=blank(49.5,1,False);upper=blank(70,1.6,True)
cup,cap,rim,film,pad,spring,rod=[load(next(lib.glob('%02d_*.step'%i))) for i in [1,3,4,5,7,8,9]]
pad=cyl(17.6,50.5,50.7)
cap=cyl(23.6,50.7,55)
for x,y in holes:cap=add(cap,cyl(2.15,50.5,50.8,x,y))
for i in range(-4,5):
 cap=add(cap,inter(cyl(23.6,54.9,67),box(-25,i*5.0-.8,54.9,50,1.6,12.1)))
cap=drill(drill(cap,1.4,50,56),3.15,55,68)
exec(code[code.index('# Lower diffuser'):code.index('pcb=drill')].replace('19.0','15.3').replace('19.7','16.0').replace('19.55','15.85'))
solids={'01_PTFE':cup,'02_V5_seat':seat,'03_fin_cap':cap,'04_rim':rim,'05_diffuser':film,'06_PCB1':pcb,'07_TIM':pad,'08_spring':spring,'09_rod':rod,'10_PCB3':upper}
for k,obj in solids.items():save(k,obj)
solids['J1_PH2']=box(19.25,-10.25,71.6,9.6,20.5,7)
for i,l in enumerate(leds):
 solids[l[0]]=rot(box(R-1.725,-1.725,47.35,3.45,3.45,2.15),-i*180/7)
for j,(x,y) in enumerate(holes):
 solids['post%d'%j]=diff(cyl(2.5,55,70,x,y),cyl(1.4,54,71,x,y))
 solids['bolt%d'%j]=add(add(cyl(1.025,43.6,49.6,x,y),cyl(1.25,49.5,71.7,x,y)),cyl(2.35,71.6,74.1,x,y))
for sgn,name in [(1,'JB'),(-1,'JA')]:
 x,w=(-8.5,17)
 for i,z0 in [(1,46.35),(3,71.6)]:
  solids[name+str(i)]=box(x,19.7 if sgn>0 else -26,z0,w,6.3,3.15)
  solids['plug'+name+str(i)]=box(x,26 if sgn>0 else -33,z0,w,7,3.15)
 solids['loom'+name]=box(x,33 if sgn>0 else -40,46.35,w,7,28.4)
# geometric interference, threaded engagement excluded by using pilot diameter at thread
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
def dist(x,y):
 d=BRepExtrema_DistShapeShape(x,y);assert d.IsDone();return d.Value()
def align(f):
 tr=gp_Trsf();tr.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(1,0,0)),radians(180));tr.SetTranslationPart(gp_Vec(-49.9,0,-68.6))
 return BRepBuilderAPI_Transform(load(f),tr,True).Shape()
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
def bound(o):
 b=Bnd_Box();BRepBndLib.Add_s(o,b);return b
bounds={k:bound(v) for k,v in solids.items()}
checks=[];bad=[]
for i,(k,o) in enumerate(solids.items()):
 for m,p in list(solids.items())[:i]:
  if bounds[k].IsOut(bounds[m]):V=0
  else:V=abs(vol(inter(o,p)))
  checks.append([k,m,V])
  if V>.0001:bad.append(checks[-1]);info('collision',k,m,V)
info('pairs',len(checks),'fail',len(bad))
with open('pairs.csv','w',newline='') as f:csv.writer(f).writerows([['A','B','mm3']]+checks)
info('fin-PCB3 gap',dist(cap,upper),'fin-post',dist(cap,solids['post0']),'led-rim',min(dist(rim,solids[l[0]]) for l in leds))
save('00_V5_assembly',compound(solids.values()),len(solids))
for f in sorted(next(out.parent.parent.glob('02_*光学*')).glob('*.stp')):
 tube=align(f);info(f.name)
 extra=[v for k,v in solids.items() if k not in ['02_V5_seat','09_rod']]
 for dz in (0,2,7,12,20,40):
  info('lift',dz,'overlap',sum(abs(vol(inter(tube,move(obj,dz)))) for obj in (seat,rod,*extra) if not bound(tube).IsOut(bound(move(obj,dz)))))
 info('tube gaps rod / PCB3 / looms',*[round(dist(tube,solids[k]),4) for k in ('09_rod','10_PCB3','loomJA','loomJB')])
(folder/'check.txt').write_text('\n'.join(log),encoding='utf8')

