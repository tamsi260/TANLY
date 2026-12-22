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
 out=root/'API_run'/'收敛测试';out.mkdir(exist_ok=True)
 src=next((root.parents[1]/'03_硬件资料').rglob('V5_3_光源柔光仿真.zmx'))
 shutil.copyfile(src,out/'energy.zmx')
 s.LoadFile(str(out/'energy.zmx'),False)
 e=s.NCE
 import time
 for N in [1,5,10]:
  if (out/f'{N}M_D9.csv').exists():continue
  for i in (6,7):
   cell=e.GetObjectAt(i).GetObjectCell(ZOSAPI.Editors.NCE.ObjectColumn.Par2)
   cell.IntegerValue=N*500000
   assert cell.IntegerValue==N*500000
  s.SaveAs(str(out/f'{N}M.zmx'))
  t=s.Tools.OpenNSCRayTrace()
  t.ClearDetectors(0);t.SplitNSCRays=False;t.ScatterNSCRays=True;t.UsePolarization=True;t.IgnoreErrors=True;t.SaveRays=False
  t.Run()
  while t.IsRunning:
   (out/'progress.txt').write_text(f'{N}M {t.Progress}%')
   time.sleep(2)
  t.WaitForCompletion()
  print(N,t.Progress,t.Succeeded,t.ErrorMessage,t.GetTotalRayEnergy(),flush=True)
  assert t.Succeeded and t.Progress==100
  t.Close()
  for j in (8,9):
   a=np.array(list(e.GetAllDetectorDataSafe(j,0))).reshape(80,80)
   assert a.sum()>0
   print(j,a.sum(),flush=True)
   np.savetxt(out/f'{N}M_D{j}.csv',a,delimiter=',')
  (out/'progress.txt').write_text(f'{N}M complete')
finally:app.CloseApplication()

