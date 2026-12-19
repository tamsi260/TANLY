import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
c=T.mean(1); r=np.hypot(c[:,0],c[:,1]); z=c[:,2]
def rep(name,m,axis): 
    k=(n[m]*axis).sum(1) if axis.ndim==2 else (n[m,axis])
    print(name,"n",m.sum(),"pos",(k>0).sum(),"neg",(k<0).sum())
for rr,lab in [(3.475,"bore wall"),(3.625,"slot wall"),(3.1,"through hole"),(3.925,"outer wall")]:
    m=(np.abs(r-rr)<0.02)
    rad=c[m]/r[m][:,None]
    rep(lab,m,rad)
m=np.abs(z-0.0)<0.005; rep("bottom z=0",m,2)
m=np.abs(z-6.0)<0.005; rep("top z=6",m,2)
m=np.abs(z-1.5)<0.02; rep("step z=1.5",m,2)
# duplicate triangles?
key=set(); dup=0
for tri in T:
    k=tuple(sorted(tuple(np.round(p,3)) for p in tri))
    if k in key: dup+=1
    key.add(k)
print("dup tris",dup,"unique",len(key))
