const comps = await eda.pcb_PrimitiveComponent.getAll();
const j1 = comps.find(c => c.designator === 'J1');
const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(j1.primitiveId);
const out = [];
for (const p of pins) {
  let bb = null;
  try { bb = await eda.pcb_Primitive.getPrimitivesBBox([p.primitiveId]); } catch(e) { bb = {err:String(e)}; }
  out.push({num:p.padNumber, net:p.net, x:p.x, y:p.y, rot:p.rotation, shape:p.pad, bbox:bb,
            w: bb && bb.maxX!==undefined ? +(bb.maxX-bb.minX).toFixed(2) : null,
            h: bb && bb.maxY!==undefined ? +(bb.maxY-bb.minY).toFixed(2) : null});
}
const d1 = comps.find(c => c.designator === 'D1');
const dp = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(d1.primitiveId);
const dout = [];
for (const p of dp) {
  let bb = null;
  try { bb = await eda.pcb_Primitive.getPrimitivesBBox([p.primitiveId]); } catch(e) { bb = {err:String(e)}; }
  dout.push({num:p.padNumber, shape:p.pad, bbox:bb, w: bb && bb.maxX!==undefined? +(bb.maxX-bb.minX).toFixed(2):null,
             h: bb && bb.maxY!==undefined? +(bb.maxY-bb.minY).toFixed(2):null});
}
const cbb = await eda.pcb_Primitive.getPrimitivesBBox([j1.primitiveId]);
return JSON.stringify({j1: out, d1: dout, j1compBBox: cbb});
