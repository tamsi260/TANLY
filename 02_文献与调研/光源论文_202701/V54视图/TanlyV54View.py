import adsk.core,adsk.fusion,adsk,traceback,struct,pathlib
out=pathlib.Path(r'E:/比赛/挑战杯/02_文献与调研/光源论文_202701/V54视图')
def log(s):
 with (out/'fusion.log').open('a',encoding='utf8') as f:f.write(str(s)+'\n')
import threading,time
handlers=[]
class Later(adsk.core.CustomEventHandler):
 def notify(self,args):export()
def run(context):
 app=adsk.core.Application.get()
 log('waiting')
 ev=app.registerCustomEvent('Tanly54Deferred')
 handler=Later();handlers.extend([handler,ev]);ev.add(handler)
 def wait():
  time.sleep(22)
  app.fireCustomEvent('Tanly54Deferred','')
 threading.Thread(target=wait,daemon=True).start()
def export():
 if (out/'done.flag').exists():return
 try:
  app=adsk.core.Application.get()
  log(app.version)
  m=app.importManager
  doc=m.importToNewDocument(m.createSTEPImportOptions(str(out/'assembly.step')))
  design=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
  root=design.rootComponent
  bodies=list(root.bRepBodies)
  for o in root.allOccurrences:bodies+=list(o.bRepBodies)
  log(len(bodies))
  for i,b in enumerate(bodies):
   bb=b.boundingBox
   log([i,b.name,b.volume,bb.minPoint.asArray(),bb.maxPoint.asArray()])
   calc=b.meshManager.createMeshCalculator()
   calc.surfaceTolerance=0.001
   mesh=calc.calculate()
   xyz=mesh.nodeCoordinatesAsDouble;idx=mesh.nodeIndices
   with (out/f'mesh{i}.bin').open('wb') as f:
    f.write(struct.pack('<II',len(xyz),len(idx)))
    f.write(struct.pack('<%sd'%len(xyz),*xyz));f.write(struct.pack('<%si'%len(idx),*idx))
  v=app.activeViewport;c=v.camera
  c.isSmoothTransition=False;c.viewOrientation=adsk.core.ViewOrientations.IsoTopRightViewOrientation;c.isFitView=True
  v.camera=c;v.refresh()
  v.saveAsImageFile(str(out/'Fusion_assembly.png'),2000,2000)
  log('success')
  (out/'done.flag').touch()
  doc.close(False)
 except:log(traceback.format_exc())
def stop(context):pass

