"""Rasterize the nominal assembly and its half section from the CAD solids."""
from fit import *
solids['tube']=tube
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
    W,H=1740,1710
    rgb=np.full((H,W,3),[245,248,249],np.uint8);depth=np.full((H,W),-1e8)
    for j,(name,solid) in enumerate(solids.items()):
        if section and name=="tube":solid=inter(solid,box(-100,0,-130,200,65,280))
        if section and j in [0,1,3,4,5,6,7]:
            solid=inter(solid,box(-35,0,-20,70,35,110))
        if section and 10<=j<24 and leds[j-10][5]>0:continue
        color=np.array(list(bytes.fromhex('65727c' if name=='tube' else colors[j] if j<9 else ('496467' if j==9 else 'f0a339'))))
        for batch in tris(solid):
            q=(batch-[-23,0,17])@M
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
    return Image.fromarray(rgb).resize((870,855),Image.Resampling.LANCZOS)
canvas=Image.new('RGB',(1390,1040),'#f5f8f9')
canvas.paste(view(True,-90,0),(0,94))
d=ImageDraw.Draw(canvas)
def label(x,y,t,n=24,c='#18384c',font='Deng'):
 d.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',n),fill=c)
label(46,25,'V4D   /   灯头与 1× 同轴镜筒的轴向剖视',34,font='Dengb')
label(48,65,'基于原镜筒 STEP 与光源总装计算   •   单位 mm   •   主镜筒上下端局部截断',20)
def point(x,z):return (435+7*(x+23),94+855*.52-7*(z-17))
for x,y in [(-28.55,39),(0,-16.8),(7.06,-4),(15.04,-9)]:
 a,b=point(x,y);d.ellipse((a-7,b-7,a+7,b+7),outline='#ff6a17',width=3)
label(882,177,'2.10    头部最近间隙',30,'#006d6c','Dengb')
label(882,232,'削平面朝主镜筒，出线口朝外。',22)
label(882,270,'轴距 49.9 − 主筒半径 20.3 − 27.5',22)
label(882,361,'20.60    到 Φ8 孔段末端',30,'#006d6c','Dengb')
label(882,416,'棒伸入 16.8，孔段末端深 37.4。',22)
label(882,454,'棒角到孔壁的径向余量约 0.536。',22)
label(882,490,'模型未标内置镜片位置。',20,'#a54414')
label(882,545,'0.075    两处单边配合间隙',30,'#a54414','Dengb')
label(882,600,'外抱箍 Φ30.15 套支管 Φ30.00',22)
label(882,638,'内止口 Φ14.05 进孔 Φ14.20',22)
label(882,676,'先检查毛刺、涂层和同轴度，再试装。',22)
label(882,770,'安装时优先空座试套，禁止靠螺钉压入。',20)
label(882,808,'镜片、相机及实际加工偏差需另核对。',20)
label(45,978,'按两份镜筒模型各检查 15 个轴向位置。装配座、盖与石英棒均未发现实体重叠。橙圈为检查位置。',22)
canvas.save(out/'V4D_镜筒配合.png')


