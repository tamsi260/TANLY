import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
T=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
def slice_area(z0):
    segs=[]
    for tri in T:
        pts=[]
        for a,b in ((0,1),(1,2),(2,0)):
            za,zb=tri[a,2],tri[b,2]
            if (za-z0)*(zb-z0)<0:
                t=(z0-za)/(zb-za); p=tri[a]+t*(tri[b]-tri[a]); pts.append(p[:2])
        if len(pts)==2 and np.linalg.norm(pts[0]-pts[1])>1e-9: segs.append((tuple(np.round(pts[0],5)),tuple(np.round(pts[1],5))))
    # orient segments consistently using signed area via boundary integration
    from collections import defaultdict
    nb=defaultdict(list)
    for i,(a,b) in enumerate(segs):
        nb[a].append((i,b)); nb[b].append((i,a))
    used=[False]*len(segs); A=0.0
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
        A+=0.5*(np.dot(x,np.roll(y,-1))-np.dot(y,np.roll(x,-1)))
    return abs(A)
vol=0
for z in many if False else [0.001,0.1,0.3,0.399,0.401,0.6,1.0,1.499,1.501,1.8,2.3,2.499,2.501,2.8,3.5,4.5,5.5,5.999]:
    a=slice_area(z); print(f"z={z}: area={a:.3f}")
