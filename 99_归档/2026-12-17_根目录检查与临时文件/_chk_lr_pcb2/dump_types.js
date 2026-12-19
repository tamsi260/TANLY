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
console.log('PCB2 head', JSON.stringify(pcb.head));
const byType = {};
for (const r of pcb.recs) (byType[r.h.type] = byType[r.h.type] || []).push(r);
for (const t of Object.keys(byType)) {
  const arr = byType[t];
  console.log(`\n===== ${t} (${arr.length}) idSample=${arr[0].h.id}`);
  const n = Math.min(arr.length, 4);
  for (let k = 0; k < n; k++) console.log(JSON.stringify(arr[k]).slice(0, 1200));
}
