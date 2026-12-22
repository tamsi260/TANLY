from cad import *
# Top-down stages, connectors already reflowed. Check actual solids against previously installed parts.
fixed=[];rows=[]
def test(stage,moving,items,steps):
 for dz in steps:
  worst=0.;hits=[]
  for name,o in moving.items():
   m=move(o,dz) if dz else o
   bb=bound(m)
   for other in items:
    if not bb.IsOut(bounds[other]):
     v=abs(vol(inter(m,solids[other])))
     if v>1e-4:hits.append((name,other,round(v,6)))
     worst=max(worst,v)
  rows.append((stage,dz,round(worst,7),str(hits)))
  if hits:print('FAIL',stage,dz,hits,flush=True)
def install(stage,keys,steps):
 test(stage,{n:solids[n] for n in keys},fixed,steps)
 fixed.extend(keys)
fixed.extend(['02_V5_seat','13_lower_silicone_oring','14_upper_silicone_oring'])
# Insert axially at fixed angle with installed elastomer envelopes
install('quartz rod',['09_rod'],[.1,1,5,10,12,20,30,40,45,47,50])
install('axial silicone',['08_axial_silicone_compressed'],[.1,1,3,10])
install('cup',['01_cup'],[.1,.5,1,2,5,10,20])
install('diffuser',['05_diffuser'],[.05,.2,.5,1,2,4,6,10,15])
install('rim',['04_rim'],[.1,.25,.5,1,2,4,6,10])
install('LED plate',['06_PCB1','JA1','JB1']+[d[0] for d in leds],[.1,.25,.5,1,2,3,5,10])
install('TIM + sink',['07_TIM','03_fin_cap'],[.1,.25,.5,1,2,5,10])
install('posts',['post%d'%i for i in range(4)],[.1,1,4,8,12,16])
install('PCB3',['10_PCB3','JA3','JB3','J1_PH2'],[.1,1,5,12,20])
for j,ang in [('JA',180),('JB',0)]:
 for n,z in [(1,z1),(3,z3)]:
  name=j+str(n)
  # Full straight FFC end approach and 2 mm outward drawer travel beyond closed body.
  test(name+' insertion',{'end':rot(box(-7.5,a,z-.15,15,20,.30),ang),'drawer':rot(box(-10.5,a+3,47.05 if n==1 else 71.6,21,2,2.45),ang)},[i for i in fixed if i!=name],[0])
fixed+=['FFC_A','FFC_B']+['washer%d'%i for i in range(4)]
install('cover',['11_shroud'],[.1,.5]+list(range(1,36)))
install('bolts',['M2.5x35_%d'%i for i in range(4)],[.1,.25,.5,1,2,4,5,6,8,10,12,16,20,25,30,35,40])
assert len(fixed)==len(solids)
with open(folder/'assembly.csv','w',newline='') as f:csv.writer(f).writerows([['stage','height_mm','max_interference_mm3','hits']]+rows)
print('samples',len(rows),'fail',sum(r[2]>1e-4 for r in rows),flush=True)
assert max(r[2] for r in rows)<=1e-4
# Sample independent lateral errors on installed CAD. Rigid components only.
def lateral(shape,x,y):
 tr=gp_Trsf();tr.SetTranslation(gp_Vec(x,y,0))
 return BRepBuilderAPI_Transform(shape,tr,True).Shape()
result=[]
def eccentric(label,moving,stationary,e,angles=(0,90,180,270)):
 for angle in angles:
  dx=e*cos(radians(angle));dy=e*sin(radians(angle))
  values=[]
  for obj in moving:
   shifted=lateral(obj,dx,dy)
   for target in stationary:
    if not bound(shifted).IsOut(bound(target)):values.append(abs(vol(inter(shifted,target))))
  result.append([label,e,angle,max(values+[0.])])
eccentric('cup + rim',[cup,rim],[seat,rod,axial],.20)
eccentric('diffuser',[film],[cup,rim],.2)
eccentric('axial ring',[axial],[seat],.15)
eccentric('cover',[shell],[seat,cap,upper,strip,solids['FFC_A'],solids['J1_PH2']]+[solids['M2.5x35_%d'%i] for i in range(4)],.22)
eccentric('bolt shank',[cyl(1.25,49.5,79.2,*holes[0])],[pcb,cap,upper,solids['post0'],solids['washer0'],shell],.10)
for f in sorted(next(out.parents[3].glob('02_*光学*')).glob('*.stp')):
 eccentric(f.stem,[align(f)],[seat,rod],.18)
with open(folder/'offset.csv','w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows([['part','offset_mm','angle_deg','max_overlap_mm3']]+result)
print('offset samples',len(result),'hits',[r for r in result if r[-1]>1e-4],flush=True)
assert max(r[-1] for r in result)<=1e-4
