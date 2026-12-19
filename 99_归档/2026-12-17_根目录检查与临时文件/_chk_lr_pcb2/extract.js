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
const layers = {};
for (const r of pcb.recs.filter(r => r.h.type === 'LAYER')) layers[r.d.layerId] = `${r.d.layerName}(${r.d.layerType})`;
console.log('LAYERS:', JSON.stringify(layers, null, 1));
console.log('ACTIVE', pcb.recs.filter(r => r.h.type === 'ACTIVE_LAYER').map(r => r.d));
const rules = pcb.recs.filter(r => r.h.type === 'RULE');
for (const r of rules) console.log('RULE', r.h.id, JSON.stringify(r.d).slice(0, 700));
console.log('RULE_SELECTORS', pcb.recs.filter(r => r.h.type === 'RULE_SELECTOR').map(r => r.h.id));
console.log('PRIMITIVE', pcb.recs.filter(r => r.h.type === 'PRIMITIVE').map(r => `${r.h.id}=${JSON.stringify(r.d)}`));
