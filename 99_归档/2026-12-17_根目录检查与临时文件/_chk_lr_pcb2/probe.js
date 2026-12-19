const fs = require('fs');
const path = require('path');
const dir = 'E:/比赛/挑战杯/_chk_lr_pcb2';
const epru = fs.readdirSync(dir).find(f => f.endsWith('.epru'));
const s = fs.readFileSync(path.join(dir, epru), 'utf8');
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
console.log('epru file:', epru);
console.log('docs:', docs.map(x => `${x.head.docType}:${x.head.uuid}:${x.recs.length}`).join(' | '));
for (const pcb of docs.filter(x => x.head.docType === 'PCB')) {
  console.log('\n==== PCB', pcb.head.uuid, 'update', new Date(pcb.head.updateTime).toISOString(), 'recs', pcb.recs.length);
  const count = {};
  for (const r of pcb.recs) count[r.h.type] = (count[r.h.type] || 0) + 1;
  console.log('types:', JSON.stringify(count));
  const ln = {};
  for (const r of pcb.recs.filter(r => r.h.type === 'LINE')) {
    const k = 'L' + r.d.layerId + (r.d.netName ? ':' + r.d.netName : '');
    ln[k] = (ln[k] || 0) + 1;
  }
  console.log('linesByLayerNet:', JSON.stringify(Object.entries(ln).sort((a, b) => b[1] - a[1]).slice(0, 40)));
  console.log('pour:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'POUR').map(r => ({ net: r.d.netName, layer: r.d.layerId, name: r.d.name, id: r.h.id }))));
  console.log('layerPhys:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'LAYER_PHYS').map(r => r.d)));
  console.log('canvas:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'CANVAS').map(r => r.d)));
  console.log('nets:', pcb.recs.filter(r => r.h.type === 'NET').map(r => r.h.id).slice(0, 200).join(','));
  console.log('ATTR keys sample:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'ATTR').slice(0, 5)));
  console.log('PAD_NET sample:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'PAD_NET').slice(0, 3)));
  console.log('VIA sample:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'VIA').slice(0, 3)));
  console.log('PAD sample:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'PAD').slice(0, 3)));
  console.log('COMPONENT sample:', JSON.stringify(pcb.recs.filter(r => r.h.type === 'COMPONENT').slice(0, 2)));
}
