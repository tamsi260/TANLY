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
 for source in [next((root/'科勒对照').glob('*.zmx')),next((root.parents[1]/'03_硬件资料').rglob('V5_3_光源柔光仿真.zmx'))]:
  with tempfile.TemporaryDirectory(dir=root,ignore_cleanup_errors=True) as tmp:
   target=Path(tmp)/source.name
   shutil.copyfile(source,target)
   s.LoadFile(str(target),False)
   print(s.SystemFile,s.Mode,flush=True)
   assert Path(s.SystemFile).resolve()==target.resolve()
   w=s.SystemData.Wavelengths
   seq=str(s.Mode)=='Sequential'
   e=s.LDE if seq else s.NCE
   rows=[]
   for i in (range(e.NumberOfSurfaces) if seq else range(1,e.NumberOfObjects+1)):
    o=e.GetSurfaceAt(i) if seq else e.GetObjectAt(i)
    rows.append([i,str(o.TypeName),o.Comment]+([o.Thickness if math.isfinite(o.Thickness) else None] if seq else []))
   data=dict(status=str(s.GetCurrentStatus()),file=source.name,mode=str(s.Mode),waves_um=[w.GetWavelength(i).Wavelength for i in range(1,w.NumberOfWavelengths+1)],rows=rows)
   print(data,flush=True)
   (root/(source.stem+'_API.json')).write_text(json.dumps(data,allow_nan=False,ensure_ascii=False,indent=2),encoding='utf8')
   s.New(False)
finally:
 app.CloseApplication()

