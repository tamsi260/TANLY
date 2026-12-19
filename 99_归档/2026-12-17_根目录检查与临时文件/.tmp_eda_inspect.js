const out = {};
const safe = async (name, fn) => { try { out[name] = await fn(); } catch (e) { out[name + '_ERR'] = String(e && e.message || e); } };
await safe('doc', () => eda.dmt_SelectControl.getCurrentDocumentInfo());
await safe('project', () => eda.dmt_Project.getCurrentProjectInfo());
await safe('pcbInfo', () => eda.dmt_Pcb.getCurrentPcbInfo());
await safe('layers', () => eda.pcb_Layer.getAllLayers());
await safe('nets', () => eda.pcb_Net.getAllNetsName());
await safe('components', () => eda.pcb_PrimitiveComponent.getAll());
await safe('pads', () => eda.pcb_PrimitivePad.getAll());
await safe('vias', () => eda.pcb_PrimitiveVia.getAll());
await safe('lines', () => eda.pcb_PrimitiveLine.getAll());
await safe('arcs', () => eda.pcb_PrimitiveArc.getAll());
await safe('pours', () => eda.pcb_PrimitivePour.getAll());
await safe('poured', () => eda.pcb_PrimitivePoured.getAll());
await safe('polylines', () => eda.pcb_PrimitivePolyline.getAll());
await safe('fills', () => eda.pcb_PrimitiveFill.getAll());
await safe('regions', () => eda.pcb_PrimitiveRegion.getAll());
await safe('holes', () => eda.pcb_PrimitiveHole.getAll());
await safe('strings', () => eda.pcb_PrimitiveString.getAll());
await safe('rule', () => eda.pcb_Drc.getRuleConfiguration?.() ?? null);
const summary = {};
for (const k of Object.keys(out)) {
  const v = out[k];
  summary[k] = Array.isArray(v) ? { count: v.length, sample: v[0] ?? null } : (v && typeof v === 'object' ? { type: 'object' } : v);
}
return { summary, keys: Object.keys(out), data: out };
