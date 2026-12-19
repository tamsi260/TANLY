import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
def load(f):
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    return np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
T=load("05_V31_MicroGrid_EndCap_Phi7p85.stl")
# repair orientation by BFS on edge adjacency
from collections import defaultdict
ek={}
for ti,tri in enumerate(T):
    for a,b in ((0,1),(1,2),(2,0)):
        k=tuple(sorted((tuple(np.round(tri[a],5)),tuple(np.round(tri[b],5)))))
        ek.setdefault(k,[]).append(ti)
adj=defaultdict(list)
for k,ts in ek.items():
    if len(ts)==2:
        adj[ts[0]].append(ts[1]); adj[ts[1]].append(ts[0])
flip=np.zeros(len(T),bool); seen=np.zeros(len(T),bool)
def edge_set(tri,f):
    a,b,c=[tri[0],tri[1],tri[2]]
    if f: b,c=c,b
    return {(tuple(np.round(a,5)),tuple(np.round(b,5))),(tuple(np.round(b,5)),tuple(np.round(c,5))),(tuple(np.round(c,5)),tuple(np.round(a,5)))}
# neighbor should share edge with opposite direction: check by comparing directed edges
for s in range(len(T)):
    if seen[s]: continue
    seen[s]=True; st=[s]
    while st:
        u=st.pop()
        eu=edge_set(T[u],flip[u])
        for w in adj[u]:
            if seen[w]: continue
            ew0=edge_set(T[w],False); ew1=edge_set(T[w],True)
            # pick orientation that makes shared edge opposite
            shared=set(map(lambda e: tuple(sorted(e)), eu))
            def conflict(fl):
                ew=edge_set(T[w],fl)
                for e in eu:
                    for f in ew:
                        if tuple(sorted(e))==tuple(sorted(f)):
                            if e==f: return True
                return False
            flip[w]=conflict(False)
            seen[w]=True; st.append(w)
T2=T.copy()
odd=np.where(flip)[0]
T2[odd]=T[odd][:,::-1]
V2=T2
signed=np.einsum("ij,ij->i",V2[:,0],np.cross(V2[:,1],V2[:,2])).sum()/6
print("flipped faces:",flip.sum(),"signed volume after repair:",round(signed,2))
