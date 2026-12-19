import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
def inside_pts(pts):
    res=np.zeros(len(pts),bool)
    for s in range(0,len(pts),300):
        P=pts[s:s+300]; cnt=np.zeros(len(P),np.int32)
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
        res[s:s+300]=cnt%2==1
    return res
for z in [2.7,3.5,4.5,5.5]:
    ang=np.arange(0,360,1.0); r=3.7
    P=np.c_[r*np.cos(np.radians(ang)),r*np.sin(np.radians(ang)),np.full(len(ang),z)]
    m=inside_pts(P)
    slots=~m
    # find runs
    runs=[]; i=0; n=len(slots)
    if slots.all(): print("all air")
    else:
        # rotate start to material
        st=np.where(~slots)[0][0]
        i=st; cnt=0
        for k in range(n+1):
            idx=(st+k)%n
            if slots[idx]: cnt+=1
            else:
                if cnt>0: runs.append((ang[idx]-cnt, ang[idx])); cnt=0
    print(f"z={z}: slots(deg):",[(round(a1+1),round(b1)) for a1,b1 in runs],"width deg:",[round(b1-a1+1) for a1,b1 in runs],"width mm:",[round(3.7*np.radians(b1-a1+1),2) for a1,b1 in runs])
