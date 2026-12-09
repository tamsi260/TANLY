const comps = await eda.pcb_PrimitiveComponent.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const standPads = await eda.pcb_PrimitivePad.getAll();
const sf = 1000; // keep 3 decimals

function r(v){ return Math.round(v*sf)/sf; }

const compOut = [];
for (const c of comps) {
  const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.primitiveId);
  compOut.push({
    des: c.designator,
    id: c.primitiveId,
    layer: c.layer,
    x: r(c.x), y: r(c.y), rot: r(c.rotation),
    fp: c.footprint && c.footprint.name,
    mfr: c.manufacturerId,
    pins: (pins||[]).map(p => ({
      num: p.padNumber, net: p.net, layer: p.layer,
      x: r(p.x), y: r(p.y), rot: r(p.rotation||0),
      shape: p.pad, hole: p.hole, metal: p.metallization,
      sm: p.solderMaskAndPasteMaskExpansion
    }))
  });
}

const out = {
  unit: 'mil',
  outline: { type:'circle', cx:2000, cy:2000, r:787.4 },
  comps: compOut,
  standalonePads: standPads.map(p => ({
    num: p.padNumber, net: p.net, layer: p.layer,
    x: r(p.x), y: r(p.y), rot: r(p.rotation||0),
    shape: p.pad, hole: p.hole, metal: p.metallization
  })),
  lines: lines.map(l => ({
    net: l.net, layer: l.layer,
    x1: r(l.startX), y1: r(l.startY), x2: r(l.endX), y2: r(l.endY),
    w: l.lineWidth, id: l.primitiveId
  })),
  vias: vias.map(v => ({
    net: v.net, x: r(v.x), y: r(v.y),
    hole: v.holeDiameter, pad: v.diameter, type: v.viaType
  }))
};
return JSON.stringify(out);
