const comps = await eda.pcb_PrimitiveComponent.getAll();
const nets = await eda.pcb_Net.getAllNetsName();
const lines = await eda.pcb_PrimitiveLine.getAll();
const outl = lines.filter(l => l.layer === 11);
const padOut = await eda.pcb_PrimitivePad.getAll();
const viaOut = await eda.pcb_PrimitiveVia.getAll();
const minMax = (arr) => {
  let x1=1e9,y1=1e9,x2=-1e9,y2=-1e9;
  for (const a of arr) { x1=Math.min(x1,a.x??a.startX); x2=Math.max(x2,a.x??a.startX); y1=Math.min(y1,a.y??a.startY); y2=Math.max(y2,a.y??a.startY); }
  return {x1,y1,x2,y2};
};
// outline geometry
let ox1=1e9,oy1=1e9,ox2=-1e9,oy2=-1e9;
for (const l of outl) { ox1=Math.min(ox1,l.startX,l.endX); ox2=Math.max(ox2,l.startX,l.endX); oy1=Math.min(oy1,l.startY,l.endY); oy2=Math.max(oy2,l.startY,l.endY); }

const compList = comps.map(c => ({
  des: c.designator,
  layer: c.layer,
  x: +(c.x).toFixed(2),
  y: +(c.y).toFixed(2),
  rot: c.rotation,
  fp: c.footprint && c.footprint.name,
  name: c.name,
  mfr: c.manufacturerId,
  pads: (c.pads||[]).map(p => p.padNumber + ':' + p.net)
}));

const viasByNet = {};
for (const v of viaOut) { const k = v.net||'(none)'; viasByNet[k]=(viasByNet[k]||0)+1; }
const vd = {};
for (const v of viaOut) { const k = (v.holeDiameter)+'/'+(v.diameter); vd[k]=(vd[k]||0)+1; }

const lineByNetLayer = {};
for (const l of lines) { const k = (l.net||'-')+'@L'+l.layer+'/'+l.lineWidth; lineByNetLayer[k]=(lineByNetLayer[k]||0)+1; }

return JSON.stringify({
  outline: {count: outl.length, bbox:[ox1,oy1,ox2,oy2], w:+(ox2-ox1).toFixed(2), h:+(oy2-oy1).toFixed(2),
            sameStartEnd: (outl.length>0 && Math.abs(outl[0].startX-outl[outl.length-1].endX)<0.5 && Math.abs(outl[0].startY-outl[outl.length-1].endY)<0.5)},
  outlineSample: outl.slice(0,4),
  nets, compList,
  viasByNet, viaDims: vd,
  padsStandalone: padOut.map(p=>({n:p.padNumber,x:p.x,y:p.y,hole:p.hole,pad:p.pad,metal:p.metallization,layer:p.layer})),
  lineWidths: lineByNetLayer
});
