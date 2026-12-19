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
const out = {};
for (const pcb of docs.filter(x => x.head.docType === 'PCB')) {
  const info = { uuid: pcb.head.uuid, update: new Date(pcb.head.updateTime).toISOString(), recs: pcb.recs.length };
  const ln = {};
  for (const r of pcb.recs.filter(r => r.h.type === 'LINE')) {
    const k = 'L' + r.d.layerId + (r.d.netName ? ':' + r.d.netName : '');
    ln[k] = (ln[k] || 0) + 1;
  }
  info.linesByLayerNet = Object.entries(ln).sort((a, b) => b[1] - a[1]).slice(0, 30);
  info.netCount = pcb.recs.filter(r => r.h.type === 'NET').length;
  info.viaCount = pcb.recs.filter(r => r.h.type === 'VIA').length;
  info.padCount = pcb.recs.filter(r => r.h.type === 'PAD').length;
  info.pour = pcb.recs.filter(r => r.h.type === 'POUR').map(r => ({ net: r.d.netName, layer: r.d.layerId, name: r.d.name }));
  info.layerPhys = pcb.recs.filter(r => r.h.type === 'LAYER_PHYS').map(r => r.d);
  info.canvas = pcb.recs.filter(r => r.h.type === 'CANVAS').map(r => r.d);
  const comps = pcb.recs.filter(r => r.h.type === 'COMPONENT');
  info.components = comps.map(c => {
    const attrs = c.d.attrs || {};
    const at = pcb.recs.filter(r => r.h.type === 'ATTR' && r.d.parentId === c.h.id).map(r => ({ k: r.d.key, v: r.d.value }));
    return { id: c.h.id, x: c.d.x, y: c.d.y, angle: c.d.angle, layer: c.d.layerId, attrs: Object.fromEntries(Object.entries(attrs).filter(([k]) => !['Reuse Block','Group ID','Channel ID','DeviceName'].includes(k))), at };
  });
  info.nets = pcb.recs.filter(r => r.h.type === 'NET').map(r => r.h.id);
  out[pcb.head.uuid] = info;
}
for (const sch of docs.filter(x => ['SCH', 'SCH_PAGE', 'BOARD', 'PANEL'].includes(x.head.docType))) {
  const types = {};
  for (const r of sch.recs) types[r.h.type] = (types[r.h.type] || 0) + 1;
  (out.schematics = out.schematics || []).push({ docType: sch.head.docType, uuid: sch.head.uuid, update: new Date(sch.head.updateTime).toISOString(), recs: sch.recs.length, types });
}
fs.writeFileSync('E:/比赛/挑战杯/03_硬件资料/03_光源与PCB设计/02_EDA工程与导出/_route_work/probe.json', JSON.stringify(out, null, 1));
console.log('written probe.json');
for (const k of Object.keys(out)) {
  if (k === 'schematics') continue;
  const v = out[k];
  console.log('PCB', k, v.update, 'comps', v.components.length, 'nets', v.netCount, 'pads', v.padCount, 'vias', v.viaCount, 'lines', v.linesByLayerNet.length ? JSON.stringify(v.linesByLayerNet.slice(0, 8)) : 'none');
  console.log('  pour', JSON.stringify(v.pour));
  console.log('  layerPhys', JSON.stringify(v.layerPhys));
}
console.log(JSON.stringify(out.schematics, null, 1));
