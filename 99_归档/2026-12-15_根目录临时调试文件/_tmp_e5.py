import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
def load(f):
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    return np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3)
V=load("05_V31_MicroGrid_EndCap_Phi7p85.stl")
T=V.reshape(-1,3,3)
z=V[:,2]
print("=== 05 profile (z bands of vertices, excluding slot-wall noise) ===")
# count vertices at each z rounded to 0.05
vals,cnt=np.unique(np.round(z,2),return_counts=True)
for v,c in zip(vals,cnt):
    if c>=20:
        m=np.isclose(z,v,atol=0.01)
        r=np.hypot(V[m,0],V[m,1])
        print(f"z={v:5.2f} n={c:4d} r[{r.min():.3f},{r.max():.3f}]")
# slots: find angular positions of vertices near outer radius at z>3
m=(np.hypot(V[:,0],V[:,1])>3.88)&(V[:,2]>3)
ang=np.degrees(np.arctan2(V[m,1],V[m,0]))
print("outer wall angles sample:", np.unique(np.round(ang,0)))
# find slot gaps: side-wall vertices where radius = 3.475..3.925 and z 2.5..6
m2=(z>2.6)&(z<5.9)&(np.hypot(V[:,0],V[:,1])>3.6)&(np.hypot(V[:,0],V[:,1])<3.9)
print("points in slot zone(r 3.6-3.9,z2.6-5.9):",m2.sum())
# print some coordinates with angles
pt=V[m2]
a=np.degrees(np.arctan2(pt[:,1],pt[:,0]))
print("slot zone angle range:", a.min(), a.max())
# cluster angles
hs=np.histogram(a,bins=72,range=(-180,180))[0]
print("angle hist (5deg bins):", hs)
# check slot widths: at z=5, take points with r between 3.47 and 3.93
m3=(np.isclose(z,6.0,atol=0.001))
pts=V[m3]
print("top face z=6: r min/max", np.hypot(pts[:,0],pts[:,1]).min(), np.hypot(pts[:,0],pts[:,1]).max())
