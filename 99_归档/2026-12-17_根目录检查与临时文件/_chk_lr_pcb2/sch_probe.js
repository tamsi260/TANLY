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
for (const dt of ['BOARD', 'SCH', 'SCH_PAGE', 'PCB']) {
  for (const d of docs.filter(x => x.head.docType === dt)) {
    console.log('\n====', dt, d.head.uuid, 'title=', d.head.title, 'recs=', d.recs.length);
    const types = {};
    for (const r of d.recs) types[r.h.type] = (types[r.h.type] || 0) + 1;
    console.log('types:', JSON.stringify(types));
    console.log('head:', JSON.stringify(d.head).slice(0, 500));
    if (dt === 'SCH' || dt === 'SCH_PAGE' || dt === 'PCB') {
      const comps = d.recs.filter(r => r.h.type === 'COMPONENT');
      console.log('comps:', comps.length);
    }
    if (dt === 'BOARD') console.log('BOARD recs sample:', JSON.stringify(d.recs.slice(0, 5).map(r => ({ t: r.h.type, d: r.d }))).slice(0, 1200));
  }
}
