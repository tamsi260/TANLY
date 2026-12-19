import sys,os,struct,glob
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
def stl_info(p):
    b=open(p,"rb").read()
    head=b[:80]
    n=struct.unpack("<I",b[80:84])[0]
    if 84+n*50==len(b) or 84+n*50<=len(b):
        tris=np.frombuffer(b,dtype=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("a","<u2")]),count=n,offset=84)
        v=tris["v"].reshape(-1,3)
        vol=0
        t=tris["v"]
        vol=np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2])).sum()/6
        return n,v.min(0),v.max(0),vol,head[:40]
    return None
for p in sorted(glob.glob(os.path.join(base,"*.stl"))):
    r=stl_info(p)
    if r:
        n,mn,mx,vol,head=r
        print(f"{os.path.basename(p):45s} tris={n:7d} min=({mn[0]:8.2f},{mn[1]:8.2f},{mn[2]:8.2f}) max=({mx[0]:8.2f},{mx[1]:8.2f},{mx[2]:8.2f}) size=({mx[0]-mn[0]:7.2f},{mx[1]-mn[1]:7.2f},{mx[2]-mn[2]:7.2f}) vol={vol/1000:9.2f}cm3")
    else:
        print(os.path.basename(p),"ascii/unknown",os.path.getsize(p))
