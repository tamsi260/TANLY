from pathlib import Path
import math, sys, tempfile, shutil, json
root=Path(__file__).resolve().parent
cache=tempfile.TemporaryDirectory(prefix='tanly_zos_',ignore_cleanup_errors=True)
shutil.copytree(root/'.zoslibs',cache.name,dirs_exist_ok=True)
sys.path.insert(0,cache.name)
import clr
base=Path(r'D:\Program Files\ANSYS Inc\v261\Zemax OpticStudio')
clr.AddReference(str(base/'ZOSAPI_NetHelper.dll'))
import ZOSAPI_NetHelper as helper
assert helper.ZOSAPI_Initializer.Initialize(str(base))
for lib in ('ZOSAPI_Interfaces.dll','ZOSAPI.dll'): clr.AddReference(str(base/lib))
import ZOSAPI
conn=ZOSAPI.ZOSAPI_Connection()
print('Connecting...',flush=True)
app=conn.CreateNewApplication()
if app is None: raise RuntimeError('No application')
try:
 print(app.LicenseStatus,app.IsValidLicenseForAPI,flush=True)
 if not app.IsValidLicenseForAPI: raise RuntimeError('Invalid API license')
 s=app.PrimarySystem
 import numpy as np
 out=root/'API_run';out.mkdir(exist_ok=True)
 src=next((root/'科勒对照').glob('*.zmx'))
 shutil.copyfile(src,out/'base.zmx')
 s.LoadFile(str(out/'base.zmx'),False)
 s.SystemData.Wavelengths.GetWavelength(1).Wavelength=.525
 L=s.LDE.GetSurfaceAt
 def rays(start,end,coords):
  t=s.Tools.OpenBatchRayTrace()
  try:
   d=t.CreateDirectUnpol(len(coords),ZOSAPI.Tools.RayTrace.RaysType.Real,start,end)
   for x,y,l,m in coords:d.AddRay(1,float(x),float(y),0.,float(l),float(m),float((1-l*l-m*m)**.5))
   t.RunAndWaitForCompletion();d.StartReadingResults()
   rows=[]
   for _ in coords:
    r=d.ReadNextResult(0,0,0,*([0.]*7))
    if not r[0]:raise ValueError(r)
    rows.append(r[1:])
   return np.array(rows)
  finally:t.Close()
 def focus(a,b,na):
  data=rays(a,b,[(0,0,j,0) for j in np.linspace(.001,na,40)])
  assert not data[:,1:3].any()
  u=data[:,6]/data[:,8];x=data[:,3]
  dz=-x@u/(u@u)
  print(a,b,dz,np.mean(x**2)**.5,np.mean((x+dz*u)**2)**.5,flush=True)
  return dz
 before="before" in sys.argv
 dz=focus(0,5,.08)
 if not before:L(4).Thickness+=dz;L(5).Thickness-=dz
 focus(0,5,.08)
 if not before:L(9).Thickness+=focus(4,10,.035)
 focus(4,10,.035)
 print([L(i).Thickness for i in range(10)],s.GetCurrentStatus(),flush=True)
 if not before:s.SaveAs(str(out/'K525.zmx'))
 rng=np.random.default_rng(42)
 for n in range(6):
  xy=rng.uniform(-.5,.5,(30000,2));ang=rng.uniform(0,2*np.pi,len(xy));r=.08*np.sqrt(rng.random(len(xy)))
  res=rays(0,10,np.column_stack([xy,r*np.cos(ang),r*np.sin(ang)]))
  res=res[(res[:,1]==0)&(res[:,2]==0)]
  h=np.histogram2d(res[:,4],res[:,3],bins=80,range=[[-4,4]]*2)[0]
  H=h if n==0 else H+h
  print(n,len(res),h.sum(),np.std(res[:,3]),flush=True)
  np.savetxt(out/('K0.csv' if before else 'K.csv'),H/H.sum(),delimiter=',')
finally:app.CloseApplication()

