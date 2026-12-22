from cad import *
# alternative solder-on flex, side view y-z
A={k:o for k,o in solids.items() if not k.startswith(('JA','JB','loom','plug'))}
def elbow(z,top):
 def tube(r):return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-7.5,29,z),gp_Dir(1,0,0)),r,15).Shape()
 return inter(diff(tube(4.08),tube(3.92)),box(-8,29,z if top else z-5,16,5,5))
strip=box(-7.5,19.8,49.24,15,9.2,.16)
for obj in [elbow(53.32,False),box(-7.5,32.92,53.32,15,.16,14.46),elbow(67.78,True),box(-7.5,19.8,71.7,15,9.2,.16)]:strip=add(strip,obj)
A['FPC_B']=strip;A['FPC_A']=rot(strip,180)
for name in ('FPC_A','FPC_B'):
 for k,p in A.items():
  if name!=k:assert abs(vol(inter(A[name],p)))<.0001,(name,k)
 for f in next(out.parent.parent.glob('02_*光学*')).glob('*.stp'):assert abs(vol(inter(align(f),A[name])))<.0001
save('FPC_option_envelope',compound(A.values()),len(A))
(folder/'FPC_check.txt').write_text('Two 15 x 0.16 mm flex envelopes, 4 mm neutral-axis bends, nominal zero interference with remaining solids and both tubes. Solder and stiffeners excluded. Not a flex manufacturing design.')

