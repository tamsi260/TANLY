import sys,os,numpy as np
sys.path.insert(0,os.path.expanduser('~/AppData/Local/Temp/tb_cad_fast1220'))
from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import *
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.BRep import BRep_Tool,BRep_Builder
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf,gp_Vec
r=STEPControl_Reader();r.ReadFile('assembly.step');r.TransferRoots()
def parts(s,t):
 ex=TopExp_Explorer(s,t)
 while ex.More():yield ex.Current();ex.Next()
ss=list(parts(r.OneShape(),TopAbs_SOLID))
assert len(ss)==44
for i,s in enumerate(ss):
 BRepMesh_IncrementalMesh(s,.025,False,.15,True)
 vs=[];fs=[]
 for f in parts(s,TopAbs_FACE):
  loc=TopLoc_Location();t=BRep_Tool.Triangulation_s(TopoDS.Face(f),loc)
  n=len(vs)
  vs.extend(t.Node(k+1).Transformed(loc.Transformation()).Coord() for k in range(t.NbNodes()))
  for k in range(t.NbTriangles()):
   a,b,c=t.Triangle(k+1).Get()
   if f.Orientation()==TopAbs_REVERSED:b,c=c,b
   fs.append([n+a-1,n+b-1,n+c-1])
 v=np.array(vs);print(i,v.min(0).round(2),v.max(0).round(2))
 np.savez(f'oc{i}',v=v,f=fs)

