import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
def load(f):
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    return np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3)
for f in ["02_Coaxial_Adapter_Holder_6x50.stl","03_Integrated_Heatsink_Cap_6x50.stl","01_PTFE_Integrating_Cavity_6x50.stl"]:
    V=load(f); r=np.hypot(V[:,0],V[:,1]); z=V[:,2]
    print("="*20,f)
    # radial profile: at outer region (r>10), z range
    for lo,hi in [(0,6),(6,10),(10,14),(14,18),(18,22),(22,26),(26,32),(32,40)]:
        m=(r>lo)&(r<hi)
        if m.sum(): print(f"r[{lo},{hi}) zmin={z[m].min():.2f} zmax={z[m].max():.2f} n={m.sum()}")
    # inner hole radius at various z
    for zz in np.unique(np.round(z,1)):
        m=np.isclose(z,zz,atol=0.06)
        if m.sum()>30:
            rr=r[m]
            print(f"  z={zz:5.1f} rmin={rr.min():6.2f} rmax={rr.max():6.2f} n={m.sum()}")
