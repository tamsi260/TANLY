"""V4A dimensional sample. OpenCascade via cadquery-ocp-novtk. All linear units mm."""
from design import *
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
# Cut the existing adapter below its flare, keep the exact skirt and rod guide.
old=load(next(source.glob('02_*.step')))
rod=move(load(next(source.glob('04_*.step'))),20)
seat=inter(old,cyl(40,-14,23))
seat=add(seat,ring(12,3.75,22.95,26))
seat=add(seat,ring(25.5,3.75,25.9,50.5))
for r,z in [(4.6,28.5),(7.15,30.3),(18.65,33.2),(24.2,49.5)]:
    seat=diff(seat,cyl(r,z,52))
seat=diff(seat,box(20,-8,43.5,8,16,10))
seat=drill(seat,1.025,39.5,52)
# Clamp holes below retained skirt top. Countercheck existing model before adding.
for t in (0,90):
    hole=rot(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(14,0,-7),gp_Dir(1,0,0)),1.25,6).Shape(),t)
    if vol(inter(seat,hole))>10:seat=diff(seat,hole)
# Lower diffuser recess is 0.25 deep, top ring 3.0 mm.
cup=add(cyl(7,31.5,33.6),cyl(18.5,33.5,46.5))
cup=diff(cup,cyl(3.65,30,33.55))
cup=diff(cup,cyl(3,33.5,34))
taper=BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0,0,33.55),gp_Dir(0,0,1)),3,13.5,8.95).Shape()
cup=diff(cup,taper);cup=diff(cup,cyl(13.5,42.5,48));cup=diff(cup,cyl(14.2,46.25,48))
rim=ring(18.5,13.5,46.5,49.5)
film=cyl(14.05,46.25,46.45)
pcb=drill(cyl(24,49.5,50.5),1.4,48,52)
pad=cyl(18,50.5,50.7)
cap=cyl(25.5,50.7,55)
for x,y in holes:cap=add(cap,cyl(2.1,50.5,50.8,x,y))
cap=drill(cap,1.4,50,56)
fins=cyl(25.5,54.9,67)
for i in range(-4,5):
    y=i*6
    strip=inter(fins,box(-26,y-.85,54.9,52,1.7,12.1))
    cap=add(cap,strip)
cap=drill(cap,3.25,55,68)
# Spring represented by a compressed annular envelope, not an O-ring section.
spring=ring(7,4.5,30.3,31.5)
solids={'01_PTFE_mixer':cup,'02_Al_mount':seat,'03_Al_cap':cap,'04_PTFE_retainer':rim,'05_diffuser':film,
        '06_PCB_blank':pcb,'07_thermal_pad':pad,'08_spring_envelope':spring,'09_quartz_ref':rod}
for key,item in solids.items():save(key,item)
for d,ch,p,t,x,y,a,k in leds:
    w,h,H=(5.2,5,1.15) if ch==5 else (2.1,2.1,1.65)
    solids[d]=rot(box(9.2-w/2,-h/2,49.5-H,w,h,H),-t)  # LED view is from -Z, +X right
for i,(key,obj) in enumerate(solids.items()):
    for k,v in list(solids.items())[:i]:
        overlap=abs(vol(inter(obj,v)))
        if overlap>.0001:raise ValueError((key,k,overlap))
save('00_V4A_assembly',compound(solids.values()),len(solids))
info('Solid pair checks:',len(solids)*(len(solids)-1)//2,'all overlaps <= 0.0001 mm3 at nominal positions.')
info('Excluded: wires, fasteners, solder, clamp O-rings, threads, microscope, tolerances, optics, heat.')
(folder/'check.txt').write_text('\n'.join(log),encoding='utf-8')
