import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.stl","06_V31_Collar_Spacer_1p5mm.stl","01_PTFE_Integrating_Cavity_6x50.stl","04_Hex_Quartz_Rod_6x50.stl"]:
    import os
    fp=base+"\\"+f
    if not os.path.exists(fp): print(f,"missing"); continue
    txt=open(fp,encoding="utf-8",errors="ignore").read()
    T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    c=T.mean(1); r=np.hypot(c[:,0],c[:,1])
    # outer wall faces: radius near max
    rmax=r.max()
    m=(r>rmax*0.995)
    out=((n[m,0]*c[m,0]+n[m,1]*c[m,1])>0).sum()
    print(f, "outer faces",m.sum(),"outward",out,"inward",m.sum()-out)
