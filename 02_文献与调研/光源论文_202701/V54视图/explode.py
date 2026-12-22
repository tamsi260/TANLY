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
def offset(i):
 z=[0,-68,145,48,24,78,108,-25,-133,213,213][i] if i<=10 else 78 if i<=24 else [177,230,272][(i-25)%3] if i<=36 else 330 if i==37 else 78 if i<=39 else 213 if i<=41 else 140
 return (0,(-35 if i==42 else 35 if i==43 else 0),z)
c=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(c)
for i,s in enumerate(ss):
 t=gp_Trsf();t.SetTranslation(gp_Vec(*offset(i)));b.Add(c,s.Moved(TopLoc_Location(t)))
w=STEPControl_Writer();w.Transfer(c,STEPControl_AsIs);w.Write('exploded.step')
rr=STEPControl_Reader();rr.ReadFile('exploded.step');rr.TransferRoots();assert len(list(parts(rr.OneShape(),TopAbs_SOLID)))==44
