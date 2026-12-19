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
const fpByUuid = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpByUuid[d.head.uuid] = d;
for (const [fid, name] of [['ea1b81c337718646','U1'], ['5322eecf00ae4b0c','J_USB'], ['337a67fb10319447','CH340N']]) {
  const fp = fpByUuid[fid];
  console.log('\n===== FP', name);
  for (const r of fp.recs) {
    if (r.h.type === 'POLY') console.log('POLY id', r.h.id, JSON.stringify(r.d).slice(0, 500));
    if (r.h.type === 'FILL') console.log('FILL id', r.h.id, JSON.stringify(r.d).slice(0, 300));
    if (r.h.type === 'ATTR') console.log('ATTR', JSON.stringify(r.d).slice(0, 200));
  }
  for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
    console.log('PAD', r.h.id, r.d.num, 'c', r.d.centerX, r.d.centerY, 'def', JSON.stringify(r.d.defaultPad).slice(0, 1600));
  }
}
