const fs = require('fs');
const path = require('path');
const dir = 'E:/比赛/挑战杯/_chk_lr_pcb2';
const epru = fs.readdirSync(dir).find(f => f.endsWith('.epru'));
const s = fs.readFileSync(path.join(dir, epru), 'utf8');
const rawLines = s.split(/\r?\n/);
let docs = [], cur = null;
for (const L of rawLines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  const dstr = L.slice(i + 2).replace(/\|\s*$/, '');
  let d; try { d = JSON.parse(dstr); } catch (e) { d = dstr; }
  if (h.type === 'DOCHEAD') { cur = { head: { ...d, _h: h }, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
console.log('DOCS:', docs.map(d => d.head.docType + '|' + d.head.uuid + '|' + (d.head.title || d.head.name || '') + '|' + JSON.stringify(d.head).slice(0, 200)).join('\n'));
const pcbDoc = docs.filter(x => x.head.docType === 'PCB').find(x => x.head.uuid === '000e899bbf339f4e');
const recs = pcbDoc.recs;
for (const t of ['META', 'CANVAS', 'POUR', 'PRIMITIVE', 'PREFERENCE', 'SILK_OPTS', 'RULE_SELECTOR', 'POLY', 'D3_ATTRIBUTE', 'PANELIZE', 'ACTIVE_LAYER']) {
  for (const r of recs.filter(r => r.h.type === t)) console.log('\n== ' + t, JSON.stringify(r.d).slice(0, 900));
}
console.log('\nELE_PLACEHOLDER sample:', JSON.stringify(recs.filter(r => r.h.type === 'ELE_PLACEHOLDER').slice(0, 3).map(r => r.d)).slice(0, 800));
console.log('ELE_PLACEHOLDER groups:', [...new Set(recs.filter(r => r.h.type === 'ELE_PLACEHOLDER').map(r => r.d.type || r.d.name || Object.keys(r.d).join(',')))].slice(0, 10));
console.log('\nVIA sample:', JSON.stringify(recs.find(r => r.h.type === 'VIA').d));
console.log('VIA all:', [...new Set(recs.filter(r => r.h.type === 'VIA').map(r => r.d.viaDiameter + '/' + r.d.holeDiameter))]);
console.log('\nLINE sample L1:', JSON.stringify(recs.find(r => r.h.type === 'LINE').d));
console.log('STRING count:', recs.filter(r => r.h.type === 'STRING').length);
for (const r of recs.filter(r => r.h.type === 'STRING').slice(0, 60)) console.log('STR', r.d.layerId, r.d.x, r.d.y, JSON.stringify(r.d.text || r.d.string || ''), JSON.stringify(r.d).slice(0, 120));
// components full list
const attrsByParent = {};
for (const r of recs.filter(r => r.h.type === 'ATTR')) { const p = r.d.parentId; (attrsByParent[p] = attrsByParent[p] || []).push(r.d); }
const comps = recs.filter(r => r.h.type === 'COMPONENT').map(r => {
  const at = attrsByParent[r.h.id] || [];
  const get = k => { const a = at.find(x => x.key === k); return a ? a.value : null; };
  return { designator: get('Designator'), footprint: get('Footprint'), device: (() => { try { return JSON.parse(r.d.attrs.DeviceName).name; } catch (e) { return r.d.attrs.DeviceName; } })(), x: r.d.x, y: r.d.y, angle: r.d.angle || 0, layerId: r.d.layerId };
});
console.log('\nCOMPONENTS', comps.length);
for (const c of comps.sort((a, b) => (a.designator || '').localeCompare(b.designator || ''))) console.log(`${c.designator}\t${c.device}\t${c.footprint}\t(${c.x.toFixed(1)},${c.y.toFixed(1)})\t${c.angle}\tL${c.layerId}`);
