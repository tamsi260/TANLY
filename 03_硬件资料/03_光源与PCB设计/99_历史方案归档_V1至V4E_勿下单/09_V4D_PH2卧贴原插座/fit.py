from build_cad import *
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
def dist(x,y):
 d=BRepExtrema_DistShapeShape(x,y)
 assert d.IsDone()
 return d.Value()
folder2=next(out.parent.parent.glob("02_*光学*"),out/'CAD_inputs')
def align(f):
 tr=gp_Trsf();tr.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(1,0,0)),radians(180))
 tr.SetTranslationPart(gp_Vec(-49.9,0,-68.6))
 return BRepBuilderAPI_Transform(load(f),tr,True).Shape()
report=[]
def logfit(*args):
 print(*args,flush=True);report.append(' '.join(map(str,args)))
head=inter(seat,box(-32,-32,25.9,64,64,25))
for f in sorted(folder2.glob('*.stp')):
 tube=align(f);logfit(f.name,'valid',BRepCheck_Analyzer(tube).IsValid(),solidcount(tube))
 logfit('head, cap, rod distance',*[round(dist(x,tube),5) for x in [head,cap,rod]])
 for dz in [0,.2,2,6.8,7.4,12,16.8,25,36.8,50,80,110,145,180]:
  vols=[abs(vol(inter(tube,move(obj,dz)))) for obj in [seat,rod,cap]]
  logfit('lift',dz,'overlap_mm3_seat_rod_cap',*[round(v,7) for v in vols])
 for t in (0,90):
  test=rot(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(18.01,0,-7),gp_Dir(1,0,0)),3,55).Shape(),t)
  logfit('M3 straight tool angle',t,'clearance',round(dist(test,tube),4),'seat',round(dist(test,seat),4))
 for x,y in holes:
  test=cyl(3,55.01,120,x,y);logfit('M2.5 vertical tool',round(x,2),round(y,2),'clearance',round(dist(test,tube),4),'cap',round(dist(test,cap),4))
 plug=box(34.35,-11,40.5,35,22,8.8)
 for key in ['02_Al_mount','03_Al_cap','06_PCB_blank']:
  clearance=dist(plug,solids[key]);assert clearance>.19
  logfit('plug sweep to',key,round(clearance,3))
 logfit('plug sweep to tube',round(dist(plug,tube),3),'socket envelope to seat',round(dist(jack,seat),4))
 if f.name.startswith("1X"):
  assembly=compound(list(solids.values())+[tube])
  writer=STEPControl_Writer();writer.Transfer(assembly,STEPControl_AsIs)
  assert writer.Write('V4D_with_tube.step')==IFSelect_RetDone
  logfit('assembly solid count',solidcount(load('V4D_with_tube.step')))
(out/'fit_check.txt').write_text('\n'.join(report),encoding='utf-8')


