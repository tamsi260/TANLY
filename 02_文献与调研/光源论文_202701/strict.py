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
 src=next((root.parents[1]/'03_硬件资料').rglob('V5_3_光源柔光仿真.zmx'))
 shutil.copyfile(src,out/'strict.zmx')
 s.LoadFile(str(out/'strict.zmx'),False)
 e=s.NCE
 t=s.Tools.OpenNSCRayTrace()
 print(t.GetTotalRayEnergy.__doc__,flush=True)
 t.ClearDetectors(0);t.SplitNSCRays=False;t.ScatterNSCRays=True;t.UsePolarization=True;t.IgnoreErrors=False;t.SaveRays=False
 t.RunAndWaitForCompletion()
 try:print(t.GetTotalRayEnergy(),flush=True)
 except Exception as ex:print(ex,flush=True)
 print(t.Progress,t.Succeeded,t.ErrorMessage,flush=True);t.Close()
 for j in [8,9]:
  a=np.array(list(e.GetAllDetectorDataSafe(j,0))).reshape(80,80)
  print(j,a.sum(),a.max(),flush=True);np.savetxt(out/f'strictD{j}.csv',a,delimiter=',')
finally:
 app.CloseApplication()

