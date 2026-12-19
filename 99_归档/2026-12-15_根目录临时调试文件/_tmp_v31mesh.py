import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
def load(f):
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    V=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3)
    return V.reshape(-1,3,3)
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.stl","06_V31_Collar_Spacer_1p5mm.stl"]:
    T=load(f); V=T.reshape(-1,3)
    print("="*30,f,"tris",len(T))
    print(" bbox",V.min(0).round(3),V.max(0).round(3))
    # volume
    v0=T[:,0];v1=T[:,1];v2=T[:,2]
    vol=abs(np.einsum("ij,ij->i",v0,np.cross(v1,v2)).sum())/6
    print(" vol mm3",round(vol,2),"(cm3",round(vol/1000,4),")")
    # edge manifold check (rounded coords)
    keys={}
    for tri in T:
        k=[tuple(np.round(p,3)) for p in tri]
        for a,b in ((0,1),(1,2),(2,0)):
            e=tuple(sorted((k[a],k[b])))
            keys[e]=keys.get(e,0)+1
    bad=sum(1 for c in keys.values() if c!=2)
    print(" edges",len(keys),"non-2",bad)
    r=np.hypot(V[:,0],V[:,1]); z=V[:,2]
    # slot analysis: points with r between 3.5 and 3.95
    m=(r>3.55)&(r<3.94)
    ang=np.degrees(np.arctan2(V[m,1],V[m,0]))
    # cluster angles
    s=np.sort(ang)
    # find gaps > 20 deg
    dif=np.diff(np.concatenate([s,s[:1]+360]))
    idx=np.where(dif>25)[0]
    starts=[s[(i+1)%len(s)] for i in idx]
    print(" slot angle clusters start:",np.round(starts,1),"count",len(idx))
    for st in starts:
        a0=st; a1=a0
        for _ in range(3):
            seg=s[(s>=a0-0.01)&(s<=a0+30)]
            if len(seg): a1=seg.max()
        pass
    # widths: for each cluster compute angular span
    for st in starts:
        seg=s[((s-st)%360)<25]
        if len(seg):
            w=(seg.max()-seg.min())
            print(f"  cluster {st:.1f}..{seg.max():.1f} span {w:.2f} deg  n={len(seg)} zmin={z[m][((ang-st)%360)<25].min():.2f} zmax={z[m][((ang-st)%360)<25].max():.2f}")
    # slot width in mm at r=3.7
    for w_deg in []: pass
    # z-level histogram with radius range
    print(" z levels:")
    for zz in np.unique(np.round(z,2)):
        q=np.isclose(z,zz,atol=0.011)
        if q.sum()>50:
            print(f"  z={zz:5.2f} n={q.sum():4d} r[{r[q].min():.3f},{r[q].max():.3f}]")
