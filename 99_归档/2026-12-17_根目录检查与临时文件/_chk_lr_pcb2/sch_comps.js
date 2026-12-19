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
const attrsByParent = {};
for (const r of sp.recs.filter(r => r.h.type === 'ATTR')) { (attrsByParent[r.d.parentId] = attrsByParent[r.d.parentId] || []).push(r.d); }
const list = sp.recs.filter(r => r.h.type === 'COMPONENT').map(r => {
  const at = attrsByParent[r.h.id] || [];
  const get = k => { const a = at.find(x => x.key === k); return a ? a.value : null; };
  return { id: r.h.id, partId: r.d.partId, designator: get('Designator'), device: get('Device'), symbol: get('Symbol'), value: get('Value'), name: get('Name'), attrs: at.filter(a => a.key && !['Symbol','Device','Footprint'].includes(a.key)).map(a => a.key + '=' + a.value).slice(0, 12) };
});
console.log('SCH comps:', list.length);
for (const c of list) console.log(c.designator, '|', c.partId, '|', c.device, '|', c.symbol, '|', JSON.stringify(c.attrs).slice(0, 300));
const fpDocs = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) { const name = (d.recs.find(r => r.h.type === 'ATTR' && r.d.key === 'Name') || {}).d; fpDocs[d.head.uuid] = (d.recs.find(r => r.h.type === 'ATTR' && r.d.key === 'Name') || { d: {} }).d.value; }
// check what follows ELE_PLACEHOLDER in raw lines
const idx = sp.recs.findIndex(r => r.h.type === 'ELE_PLACEHOLDER');
console.log('\nFirst ELE_PLACEHOLDER at', idx);
for (const r of sp.recs.slice(idx, idx + 8)) console.log(r.h.type, JSON.stringify(r.h).slice(0, 160), JSON.stringify(r.d).slice(0, 260));
