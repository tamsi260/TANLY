import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
txt=open(base+"\\05_V31_MicroGrid_EndCap_Phi7p85.stl",encoding="utf-8",errors="ignore").read()
V=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
signed=np.einsum("ij,ij->i",V[:,0],np.cross(V[:,1],V[:,2])).sum()/6
print("signed volume:",round(signed,2),"mm3")
# orientation consistency
from collections import defaultdict
d=defaultdict(list)
for ti,tri in enumerate(V):
    for a,b in ((0,1),(1,2),(2,0)):
        d[(tuple(np.round(tri[a],4)),tuple(np.round(tri[b],4)))].append(ti)
# check each directed edge pair appears once and reverse appears once
bad=0; tot=0
for (a,b),lis in d.items():
    tot+=len(lis)
    if len(lis)!=1: bad+=len(lis)
print("directed edges",tot,"dups",bad)
# check shells count via components
par=list(range(len(V)))
def find(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
def uni(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: par[ra]=rb
emap={}
for ti,tri in enumerate(V):
    for a,b in ((0,1),(1,2),(2,0)):
        k=tuple(sorted((tuple(np.round(tri[a],4)),tuple(np.round(tri[b],4)))))
        if k in emap: uni(ti,emap[k])
        else: emap[k]=ti
print("shells:",len({find(i) for i in range(len(V))}))
# normals radial check for outer surface
c=V.mean(0)
n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)
cen=V.mean(1)
r=np.hypot(cen[:,0],cen[:,1])
m=(r>3.8)&(np.abs(cen[:,2]-3)<0.01)
dot=np.einsum("ij,ij->i",n[m],cen[m])  # outward if >0
print("outer wall faces:",m.sum(),"outward:",(dot>0).sum(),"inward:",(dot<0).sum())
