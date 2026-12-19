const fs = require('fs');
const p = 'E:/比赛/挑战杯/03_硬件资料/03_光源与PCB设计/02_EDA工程与导出/_route_work/LED驱动板-3_.epru';
const s = fs.readFileSync(p, 'utf8');
const lines = s.split(/\r?\n/);
let docs = [];
let cur = null;
for (const L of lines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  const dstr = L.slice(i + 2).replace(/\|\s*$/, '');
  let d;
  try { d = JSON.parse(dstr); } catch (e) { d = dstr; }
  if (h.type === 'DOCHEAD') { cur = { head: { ...d, _h: h }, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
const pcb = docs.find(x => x.head.docType === 'PCB' && x.head.uuid === '000e899bbf339f4e');
// widths by layer
const w = {};
for (const r of pcb.recs.filter(r => r.h.type === 'LINE')) {
  const k = 'L' + r.d.layerId + ' w' + r.d.width + (r.d.netName ? ' :' + r.d.netName : '');
  w[k] = (w[k] || 0) + 1;
}
console.log('line width groups:');
for (const [k, v] of Object.entries(w).sort((a, b) => b[1] - a[1]).slice(0, 50)) console.log(' ', k, v);
// sample lines per layer
for (const ly of [1, 2, 15, 16]) {
  const arr = pcb.recs.filter(r => r.h.type === 'LINE' && r.d.layerId === ly);
  console.log('--- layer', ly, arr.length);
  for (const r of arr.slice(0, 4)) console.log(' ', JSON.stringify(r.h), JSON.stringify(r.d));
}
// net names
const nets = pcb.recs.filter(r => r.h.type === 'NET').map(r => r.h.id);
console.log('NET ids', JSON.stringify(nets));
// pad_net counts by net
const pn = {};
for (const r of pcb.recs.filter(r => r.h.type === 'PAD_NET')) pn[r.d.padNet] = (pn[r.d.padNet] || 0) + 1;
console.log('PAD_NET nets', JSON.stringify(Object.entries(pn).sort((a, b) => b[1] - a[1])));
// component bbox from pads? print attrs keys for a component
const c0 = pcb.recs.find(r => r.h.type === 'COMPONENT');
console.log('comp attrs', JSON.stringify(c0.d.attrs));
const attrsFor0 = pcb.recs.filter(r => r.h.type === 'ATTR' && r.d.parentId === c0.h.id).map(r => r.d.key + '=' + String(r.d.value).slice(0, 60));
console.log('ATTRs', attrsFor0);
// board outline
const poly = pcb.recs.find(r => r.h.type === 'POLY');
console.log('POLY', JSON.stringify(poly));
// pad layer ids distribution
const pl = {};
for (const r of pcb.recs.filter(r => r.h.type === 'PAD')) { pl[r.d.layerId + ':' + r.d.padType] = (pl[r.d.layerId + ':' + r.d.padType] || 0) + 1; }
console.log('PAD layer:type', JSON.stringify(pl));
