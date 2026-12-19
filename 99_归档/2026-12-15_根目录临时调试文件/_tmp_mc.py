import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
def inside_pts(pts):
    res=np.zeros(len(pts),bool)
    for s in range(0,len(pts),200):
        P=pts[s:s+200]
        cnt=np.zeros(len(P),np.int32)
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
pts=np.array([[0,0,3.0],[3.7,0,3.0],[3.7,0,2.0],[3.6,0,1.0],[3.7,0,0.2],[2.0,0,0.2],[0,0,0.2],[3.2,0,0.2],[3.7,2.14,3.0],[3.7,0,3.9],[3.6,0,1.8],[3.7,0,1.0],[3.5,0,1.0]])
print(inside_pts(pts))
rng=np.random.default_rng(1)
N=40000
rr=np.sqrt(rng.uniform(0.0,3.93**2,N)); th=rng.uniform(0,2*np.pi,N)
P=np.c_[rr*np.cos(th),rr*np.sin(th),rng.uniform(0,6,N)]
ins=inside_pts(P)
vol=ins.mean()*np.pi*3.93**2*6
print("MC volume",round(vol,1),"inside frac",round(ins.mean(),4),"analytic vol",ins.mean()*np.pi*3.93**2*6)
