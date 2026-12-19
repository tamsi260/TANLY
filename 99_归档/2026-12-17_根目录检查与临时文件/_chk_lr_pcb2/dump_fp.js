const fs = require('fs');
const path = require('path');
const dir = 'E:/比赛/挑战杯/_chk_lr_pcb2';
const epru = fs.readdirSync(dir).find(f => f.endsWith('.epru'));
const s = fs.readFileSync(path.join(dir, epru), 'utf8');
const lines = s.split(/\r?\n/);
let docs = [], cur = null;
for (const L of lines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  const dstr = L.slice(i + 2).replace(/\|\s*$/, '');
  let d; try { d = JSON.parse(dstr); } catch (e) { d = dstr; }
  if (h.type === 'DOCHEAD') { cur = { head: { ...d, _h: h }, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
const pcb = docs.filter(x => x.head.docType === 'PCB').find(x => x.head.uuid === '000e899bbf339f4e');
// collect footprint references used in PCB2
const attrs = pcb.recs.filter(r => r.h.type === 'ATTR' && r.d.key === 'Footprint');
const fpIds = [...new Set(attrs.map(r => r.d.value))];
console.log('footprint ids used by PCB2:', fpIds.length);
for (const fid of fpIds) {
  const fp = docs.find(x => x.head.docType === 'FOOTPRINT' && x.head.uuid === fid) || docs.find(x => x.head.uuid === fid);
  if (!fp) { console.log('MISSING FP', fid); continue; }
  console.log('\n#### FP', fid, 'docuuid', fp.head.uuid, 'recs', fp.recs.length);
  console.log('head', JSON.stringify(fp.head).slice(0, 500));
  const byType = {};
  for (const r of fp.recs) (byType[r.h.type] = byType[r.h.type] || []).push(r);
  console.log('types', JSON.stringify(Object.fromEntries(Object.entries(byType).map(([k, v]) => [k, v.length]))));
  for (const t of ['PAD', 'LINE', 'POLY', 'CIRCLE', 'ARC', 'FILL']) {
    if (byType[t]) for (const r of byType[t].slice(0, 6)) console.log(t, JSON.stringify(r).slice(0, 700));
  }
}
