const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const pcb = await eda.dmt_Pcb.getCurrentPcbInfo();
const layers = await eda.pcb_Layer.getAllLayers();
const copper = (layers||[]).filter(l => l && (l.type === 'COPPER' || String(l.layerType||'').match(/COPPER/)));
const comps = await eda.pcb_PrimitiveComponent.getAll();
const pads = await eda.pcb_PrimitivePad.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();
const pours = await eda.pcb_PrimitivePour.getAll();
const nets = await eda.pcb_Net.getAllNetsName();
return JSON.stringify({
  doc: doc, pcb: pcb,
  layerCount: (layers||[]).length,
  layers: (layers||[]).map(l => l.type || l.layerType || JSON.stringify(l).slice(0,120)),
  compCount: (comps||[]).length,
  padCount: (pads||[]).length,
  viaCount: (vias||[]).length,
  lineCount: (lines||[]).length,
  pourCount: (pours||[]).length,
  netCount: (nets||[]).length,
  sampleComp: (comps||[])[0] ? JSON.stringify((comps||[])[0]).slice(0,1500) : null,
  samplePad: (pads||[])[0] ? JSON.stringify((pads||[])[0]).slice(0,1500) : null,
  sampleLine: (lines||[])[0] ? JSON.stringify((lines||[])[0]).slice(0,800) : null,
  sampleVia: (vias||[])[0] ? JSON.stringify((vias||[])[0]).slice(0,800) : null,
  samplePour: (pours||[])[0] ? JSON.stringify((pours||[])[0]).slice(0,800) : null
});
