from pathlib import Path as P
import collections,sys,struct
sys.path.insert(0,str(P.home()/'AppData/Local/Temp/tb_cad_fast1220'))
d=P(__file__).resolve().parent/'打印4件';d.mkdir(exist_ok=True)
cad=d.parent/'CAD'
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
import os
os.chdir(cad)
for i,n in [('01','积分腔'),('02','主夹持座'),('04','压圈'),('11','上壳')]:
 r=STEPControl_Reader();print(r.ReadFile(str(next(P('.').glob('02_print_pilots.step' if i=='02' else i+'_*step')))));r.TransferRoots();shape=r.OneShape()
 BRepMesh_IncrementalMesh(shape,.012,False,.09,True).Perform()
 w=StlAPI_Writer();w.ASCIIMode=False
 f=d/(i+'_'+n+'.stl');tmp=P('v55_print_'+i+'.stl');assert w.Write(shape,str(tmp))
 b=tmp.read_bytes();tmp.replace(f);edges=collections.Counter();pts=set()
 for row in struct.iter_unpack('<12fH',b[84:]):
  t=[row[j:j+3] for j in (3,6,9)]
  pts.update(t)
  for a,c in zip(t,t[1:]+t[:1]):edges[tuple(sorted((a,c)))]+=1
 assert set(edges.values())=={2}
 print(n,collections.Counter(edges.values()),[round(max(a)-min(a),3) for a in zip(*pts)])