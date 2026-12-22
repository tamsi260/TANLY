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
 out=Path(r'E:/比赛/挑战杯/10_实拍与光谱测量数据/05_仿真数据/1222')/'原版GIA';out.mkdir(exist_ok=True)
 src=root/'科勒对照'/'科勒照明2.zmx'
 for ext in ['.zmx','.CFG','.ZDA']:shutil.copyfile(src.with_suffix(ext),out/('original'+ext))
 s.LoadFile(str(out/'original.zmx'),False)
 a=s.Analyses.New_Analysis_SettingsFirst(ZOSAPI.Analysis.AnalysisIDM.GeometricImageAnalysis)
 g=a.GetSettings()
 g.LoadFrom(str(out/'original.CFG'))
 g=g.__implementation__ if hasattr(g,'__implementation__') else g
 print(g.Surface.GetSurfaceNumber(),g.Field.GetFieldNumber(),g.File,g.NumberOfPixels,g.RaysX1000,flush=True)
 for j in [10,9]:
  g.Surface.SetSurfaceNumber(j)
  a.ApplyAndWaitForCompletion()
  r=a.GetResults()
  print(j,r.NumberOfDataGrids,r.GetTextFile(str(out/f'S{j}.txt')),flush=True)
  if r.NumberOfDataGrids:
   h=r.GetDataGrid(0)
   v=np.array(list(h.Values)).reshape(h.Ny,h.Nx)
   print(h.MinX,h.MinY,h.Dx,h.Dy,v.max(),v.sum(),flush=True)
   np.savetxt(out/f'S{j}.csv',v,delimiter=',')
finally:app.CloseApplication()

