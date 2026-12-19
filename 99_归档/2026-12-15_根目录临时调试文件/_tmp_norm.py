import sys,re,numpy as np
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.stl","06_V31_Collar_Spacer_1p5mm.stl","01_PTFE_Integrating_Cavity_6x50.stl"]:
    txt=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    print("==",f,"head:",txt[:80].replace("\n"," "))
    normals=np.array(re.findall(r"facet\s+normal\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float)
    V=np.array(re.findall(r"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)",txt),dtype=float).reshape(-1,3,3)
    cn=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0])
    ln=np.linalg.norm(cn,axis=1); ln[ln==0]=1
    cn=cn/ln[:,None]; nn=normals/np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
    dot=(cn*nn).sum(1)
    print(" tris",len(V),"norms",len(normals),"zero-norm",(np.linalg.norm(normals,axis=1)<1e-9).sum(),"agree>0",(dot>0).sum(),"disagree",(dot<0).sum())
    # signed volume original
    sv=np.einsum("ij,ij->i",V[:,0],np.cross(V[:,1],V[:,2])).sum()/6
    print(" signed vol raw",round(sv,1))
