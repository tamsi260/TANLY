import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
def inside_pts(pts):
    res=np.zeros(len(pts),bool)
    for s in range(0,len(pts),200):
        P=pts[s:s+200]; cnt=np.zeros(len(P),np.int32)
        px=P[:,0][:,None]; py=P[:,1][:,None]; pz=P[:,2][:,None]
        for tri in T:
            a,b,c=tri
            d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(d)<1e-12: continue
            u=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d
            v=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d
            m=(u>=0)&(v>=0)&(u+v<=1)
            zz=a[2]+u*(c[2]-a[2])+v*(b[2]-a[2])
            cnt+=(m&(zz>pz)).sum(1)
        res[s:s+200]=cnt%2==1
    return res
angs=[0,30,60,90,120,150,180,210,240,270,300,330]
zs=[0.2,0.7,1.2,1.6,1.8,2.0,2.3,2.6,3.0,4.0,5.5]
pts=[]
for z in zs:
    for a in angs:
        pts.append([3.7*np.cos(np.radians(a)),3.7*np.sin(np.radians(a)),z])
r=inside_pts(np.array(pts)).reshape(len(zs),len(angs))
print("r=3.7 material (True=material) rows z, cols angle")
print("      "+" ".join(f"{a:3d}" for a in angs))
for z,row in zip(zs,r): print(f"z={z:4.1f} "+" ".join("  X" if v else "  ." for v in row))
# radial scan at 30 deg
rs=np.arange(3.0,3.95,0.05)
pts2=np.array([[rr*np.cos(np.radians(30)),rr*np.sin(np.radians(30)),z] for z in zs for rr in rs])
r2=inside_pts(pts2).reshape(len(zs),len(rs))
print("radial scan at 30deg, cols r:",np.round(rs,2))
for z,row in zip(zs,r2): print(f"z={z:4.1f} "+"".join("X" if v else "." for v in row))
