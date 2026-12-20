"""Rasterize the nominal assembly and its half section from the CAD solids."""
from build_cad import *
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from PIL import Image,ImageDraw,ImageFont
import numpy as np
def tris(s):
    BRepMesh_IncrementalMesh(s,0.025,False,0.09,True)
    it=TopExp_Explorer(s,TopAbs_FACE)
    while it.More():
        face=TopoDS.Face(it.Current());loc=TopLoc_Location()
        tri=BRep_Tool.Triangulation_s(face,loc)
        if tri:
            T=loc.Transformation()
            points=np.array([tri.Node(i).Transformed(T).Coord() for i in range(1,tri.NbNodes()+1)])
            ids=np.array([tri.Triangle(i).Get() for i in range(1,tri.NbTriangles()+1)],dtype=int)-1
            if len(ids):
                if face.Orientation()==TopAbs_REVERSED:ids=ids[:,::-1]
                yield points[ids]
        it.Next()
colors=['ddf1ee','57748b','8298a9','badfd8','eab15b','245753','435559','203245','51c2db']
def view(section,ang,elev):
    z=np.array([0.,0.,1.]);u=np.r_[xy(1,ang+90),0.]
    w=np.r_[xy(cos(radians(elev)),ang),sin(radians(elev))]
    v=np.cross(w,u)
    M=np.array([u,-v,w]).T
    W,H=1240,1580
    rgb=np.full((H,W,3),[245,248,249],np.uint8);depth=np.full((H,W),-1e8)
    for j,(name,solid) in enumerate(solids.items()):
        if section and j==2:continue
        if section and j in [0,1,3,4,5,6,7]:
            solid=inter(solid,box(-35,0,-20,70,35,110))
        if section and j>=10 and leds[j-10][5]>0:continue
        color=np.array(list(bytes.fromhex(colors[j] if j<9 else ('496467' if j==9 else 'f0a339'))))
        for batch in tris(solid):
            q=(batch-[0,0,25])@M
            normals=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
            q=q*16+[W*.5,H*.52,0]
            for tri,n in zip(q,normals):
                if n[2]>-1e-10:continue
                light=-n/np.linalg.norm(n)
                shade=.46+.53*max(0,np.dot(light,[-.5,-.62,.60]))+.1*light[2]
                c=np.clip(color*shade,0,255).astype('uint8')
                l,t=tri[:,:2].min(0).astype(int);r,b=tri[:,:2].max(0).astype(int)
                l=max(l,0);t=max(t,0);r=min(r+1,W);b=min(b+1,H)
                if l>=r or t>=b:continue
                a,b1,c1=tri
                dx,dy,dz=b1-a;ex,ey,ez=c1-a
                yy,xx=np.ogrid[t:b,l:r]
                x=xx-a[0];y=yy-a[1];det=dx*ey-dy*ex
                U=(x*ey-y*ex)/det;V=(y*dx-x*dy)/det
                D=depth[t:b,l:r];ZZ=a[2]+U*dz+V*ez
                mask=(U>=-1e-8)&(V>=-1e-8)&(U+V<=1.00000001)&(ZZ>D)
                D[mask]=ZZ[mask];rgb[t:b,l:r][mask]=c
    return Image.fromarray(rgb).resize((620,790),Image.Resampling.LANCZOS)
canvas=Image.new('RGB',(1240,945),'#f5f8f9')
canvas.paste(view(False,-45,22),(0,80))
canvas.paste(view(True,-76,11),(620,80))
d=ImageDraw.Draw(canvas)
for x,t in [(45,'01    散热盖与金属装配台'),(659,'02    去盖剖视与棒端配合')]:
    d.text((x,36),t,font=ImageFont.truetype('C:/Windows/Fonts/Dengb.ttf',26),fill='#122f41')
d.line((620,40,620,867),fill='#d2dfe5',width=1)
d.text((45,885),'V4D     /     浅青为 PTFE，蓝色为石英棒，黄色薄层为可拆扩散片。灯珠使用外形包络，右侧为插座包络。',font=ImageFont.truetype('C:/Windows/Fonts/Deng.ttf',19),fill='#254657')
canvas.save(out/'V4D_装配与剖切.png')






