import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
V=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
def slice_area(z0):
    segs=[]
    for tri in V:
        pts=[]
        for a,b in ((0,1),(1,2),(2,0)):
            za,zb=tri[a,2],tri[b,2]
            if (za-z0)*(zb-z0)<0:
                t=(z0-za)/(zb-za); p=tri[a]+t*(tri[b]-tri[a]); pts.append(p[:2])
        if len(pts)==2: segs.append((tuple(np.round(pts[0],4)),tuple(np.round(pts[1],4))))
    # chain into loops
    from collections import defaultdict
    nb=defaultdict(list)
    for i,(a,b) in enumerate(segs):
        nb[a].append((i,b)); nb[b].append((i,a))
    used=[False]*len(segs); area=0
    for i in range(len(segs)):
        if used[i]: continue
        used[i]=True; start=segs[i][0]; cur=segs[i][1]; loop=[start]
        while cur!=start:
            loop.append(cur); nxt=None
            for j,p in nb[cur]:
                if not used[j]: used[j]=True; nxt=p; break
            if nxt is None: break
            cur=nxt
        a=np.array(loop); x=a[:,0]; y=a[:,1]
        area+=abs(np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1)))/2
    return area,len(segs)
tot=0
for z in [0.2,0.8,2.0,2.4,2.6,3.0,4.0,5.0,5.9]:
    a,n=slice_area(z)
    print(f"z={z}: area={a:.2f} mm^2 segs={n}")
    tot+=a*0.1
print("approx volume by naive spacing:",round(tot,1))
# Monte Carlo volume
rng=np.random.default_rng(0)
# point-in-solid: count ray crossings along +x for each point using triangles
def inside(pts):
    # cast ray +z
    res=np.zeros(len(pts),dtype=bool)
    x=pts[:,0];y=pts[:,1]
    for tri in V:
        # barycentric in xy
        a,b,c=tri[:,0],tri[:,1],tri[:,2]
        d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-12: continue
        u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d
        v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
        m=(u>=0)&(v>=0)&(u+v<=1)
        zz=a[2]+u*(c[2]-a[2])+v*(b[2]-a[2])
        res[m]=~res[m]
    return res
# MC within annulus
N=200000
rr=np.sqrt(rng.uniform(3.0**2,3.93**2,N)); th=rng.uniform(0,2*np.pi,N)
P=np.c_[rr*np.cos(th),rr*np.sin(th),rng.uniform(0,6,N)]
ins=inside(P)
vol=ins.mean()*(np.pi*(3.93**2-3.0**2))*6
print("MC volume:",round(vol,1),"mm3")
