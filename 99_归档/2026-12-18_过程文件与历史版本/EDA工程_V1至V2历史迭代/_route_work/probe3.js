const fs = require('fs');
const p = 'E:/比赛/挑战杯/03_硬件资料/03_光源与PCB设计/02_EDA工程与导出/_route_work/LED驱动板-3_.epru';
const lines = fs.readFileSync(p, 'utf8').split(/\r?\n/);
let docs = [];
let cur = null;
for (const L of lines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  let d;
  try { d = JSON.parse(L.slice(i + 2).replace(/\|\s*$/, '')); } catch (e) { d = null; }
  if (h.type === 'DOCHEAD') { cur = { head: d, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
const pcb = docs.find(x => x.head.docType === 'PCB' && x.head.uuid === '000e899bbf339f4e');
// component designators and device names
const amap = {};
for (const r of pcb.recs.filter(r => r.h.type === 'ATTR')) {
  (amap[r.d.parentId] = amap[r.d.parentId] || {})[r.d.key] = r.d.value;
}
console.log('COMPONENTS:');
for (const c of pcb.recs.filter(r => r.h.type === 'COMPONENT')) {
  const a = amap[c.h.id] || {};
  const dev = JSON.parse(c.d.attrs.DeviceName || '{}');
  console.log(' ', c.h.id, a.Designator || '?', dev.name || '', 'at', c.d.x, c.d.y, 'ang', c.d.angle, 'layer', c.d.layerId, 'fp', a.Footprint);
}
// pads: sample 5 full records
const pads = pcb.recs.filter(r => r.h.type === 'PAD');
console.log('PAD sample:', JSON.stringify(pads.slice(0, 3).map(r => ({ h: r.h, d: r.d })), null, 1).slice(0, 2500));
// pads with hole vs without; attrsMap sample
let withHole = 0, noHole = 0;
for (const r of pads) { if (r.d.hole) withHole++; else noHole++; }
console.log('pads withHole', withHole, 'noHole', noHole);
console.log('pad num samples', pads.slice(0, 20).map(r => r.d.num + '/' + r.d.layerId + '/' + (r.d.hole ? 'H' : 'N')).join(' '));
// footprint docs count of PAD records
const fps = docs.filter(x => x.head.docType === 'FOOTPRINT');
for (const f of fps.slice(0, 5)) {
  const types = {};
  for (const r of f.recs) types[r.h.type] = (types[r.h.type] || 0) + 1;
  console.log('FOOTPRINT', f.head.uuid, JSON.stringify(types));
}
// board docs META
for (const b of docs.filter(x => x.head.docType === 'BOARD')) {
  console.log('BOARD', b.head.uuid, JSON.stringify(b.recs.map(r => r.d)));
}
