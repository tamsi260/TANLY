import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.stl","06_V31_Collar_Spacer_1p5mm.stl"]:
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    v=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float)
    V=v.reshape(-1,3)
    r=np.hypot(V[:,0],V[:,1])
    print("="*30,f)
    print("n tris",len(V)//3,"z values:", np.unique(np.round(V[:,2],4))[:40])
    print("r values (unique rounded 3):", np.unique(np.round(r,3)))
    if "05" in f:
        for z0 in np.unique(np.round(V[:,2],3)):
            m=np.isclose(V[:,2],z0,atol=1e-3)
            print(f"z={z0:6.3f} n={m.sum():4d} rmin={r[m].min():.3f} rmax={r[m].max():.3f}")
