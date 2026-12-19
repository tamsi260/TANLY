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
const sp = docs.find(x => x.head.docType === 'SCH_PAGE' && x.head.uuid === '81f817f4de4c638f');
const sh = docs.find(x => x.head.docType === 'SYMBOL');
console.log('SYMBOL sample doc keys', docs.filter(x => x.head.docType === 'SYMBOL').length);
for (const r of sp.recs.filter(r => r.h.type === 'COMPONENT').slice(0, 4)) console.log('\nCOMP', JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 900));
const attrs = sp.recs.filter(r => r.h.type === 'ATTR');
for (const r of attrs.slice(0, 14)) console.log('\nATTR', JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 350));
for (const r of sp.recs.filter(r => r.h.type === 'WIRE').slice(0, 5)) console.log('\nWIRE', JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 400));
for (const r of sp.recs.filter(r => r.h.type === 'LINE').slice(0, 4)) console.log('\nLINE', JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 300));
for (const r of sp.recs.filter(r => r.h.type === 'ELE_PLACEHOLDER').slice(0, 4)) console.log('\nELEP', JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 300));
// find symbol docs used by components
const comps = sp.recs.filter(r => r.h.type === 'COMPONENT');
console.log('\ncomps:', comps.length);
const symUuids = [...new Set(comps.map(c => c.d.symbol || (c.d.attrs && c.d.attrs.Symbol)))];
console.log('symbol field sample:', JSON.stringify(comps[0].d));
