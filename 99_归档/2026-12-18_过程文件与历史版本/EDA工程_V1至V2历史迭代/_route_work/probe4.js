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
const pads = pcb.recs.filter(r => r.h.type === 'PAD');
console.log('total pads', pads.length);
console.log('first 40 numbers:', pads.slice(0, 40).map(r => `${r.d.num}@L${r.d.layerId}/${r.d.padType}/${r.d.hole ? 'H' : 'N'}/${r.d.defaultPad?.padType}`).join('  '));
// group by prefix of num
const pref = {};
for (const r of pads) { const p = r.d.num.replace(/[0-9]+$/, ''); pref[p] = (pref[p] || 0) + 1; }
console.log('num prefixes', JSON.stringify(pref));
// sample pad with num '1'
const s = pads.find(r => r.d.num === '1');
console.log('PAD num=1:', JSON.stringify(s));
// look at all keys for pads that have attrsMap non-empty
let nonEmpty = 0;
for (const r of pads) { if (r.d.attrsMap && Object.keys(r.d.attrsMap).length) nonEmpty++; }
console.log('attrsMap nonEmpty', nonEmpty);
// check whether footprint docs have pads
const fps = docs.filter(x => x.head.docType === 'FOOTPRINT');
console.log('footprints', fps.length);
for (const f of fps) { const t = {}; for (const r of f.recs) t[r.h.type] = (t[r.h.type] || 0) + 1; console.log(f.head.uuid, JSON.stringify(t)); }
// PAD_NET sample few with component's designator
const amap = {};
for (const r of pcb.recs.filter(r => r.h.type === 'ATTR')) { (amap[r.d.parentId] = amap[r.d.parentId] || {})[r.d.key] = r.d.value; }
const pn = pcb.recs.filter(r => r.h.type === 'PAD_NET');
for (const r of pn.slice(0, 12)) { let id; try { id = JSON.parse(r.h.id); } catch (e) { id = r.h.id; } console.log('PAD_NET', JSON.stringify(id), r.d.padNet, 'comp', amap[id[1]]?.Designator); }
