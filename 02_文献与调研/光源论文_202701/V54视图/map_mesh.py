import numpy as np
m={}
for i in range(44):
 with open(f'mesh{i}.bin','rb') as f:
  n,k=np.fromfile(f,'<i4',2)
  v=np.fromfile(f,'<f8',n).reshape(-1,3)*10
  faces=np.fromfile(f,'<i4',k).reshape(-1,3)
 a=np.load(f'oc{i}.npz')['v']
 err=max(abs(a.min(0)-v.min(0)).max(),abs(a.max(0)-v.max(0)).max())
 if err>.1:print(i,err)
 assert err<.1
 m['v'+str(i)]=v;m['f'+str(i)]=faces
np.savez('mapped',**m)
