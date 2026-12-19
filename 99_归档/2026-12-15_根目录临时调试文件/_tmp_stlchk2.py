import sys,os,glob,re
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for p in sorted(glob.glob(os.path.join(base,"*.stl"))):
    txt=open(p,encoding="utf-8",errors="ignore").read()
    nums=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float)
    v=nums.reshape(-1,3)
    T=v.reshape(-1,3,3)
    vol=np.einsum("ij,ij->i",T[:,0],np.cross(T[:,1],T[:,2])).sum()/6
    mn=v.min(0); mx=v.max(0)
    print(f"{os.path.basename(p):45s} tris={len(T):7d} min=({mn[0]:8.2f},{mn[1]:8.2f},{mn[2]:8.2f}) max=({mx[0]:8.2f},{mx[1]:8.2f},{mx[2]:8.2f}) size=({mx[0]-mn[0]:7.2f},{mx[1]-mn[1]:7.2f},{mx[2]-mn[2]:7.2f}) vol={vol/1000:9.2f}cm3")
