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
const pcb = docs.filter(x => x.head.docType === 'PCB').find(x => x.head.uuid === '000e899bbf339f4e');
const recs = pcb.recs;
const fps = {}; for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fps[d.head.uuid] = d;
const attrsByParent = {}; for (const r of recs.filter(r => r.h.type === 'ATTR')) { (attrsByParent[r.d.parentId] = attrsByParent[r.d.parentId] || []).push(r.d); }
const comps = recs.filter(r => r.h.type === 'COMPONENT').map(r => { const at = attrsByParent[r.h.id] || []; const g = k => { const a = at.find(x => x.key === k); return a ? a.value : null; }; return { id: r.h.id, d: g('Designator'), fp: g('Footprint'), x: r.d.x, y: r.d.y, a: r.d.angle || 0 }; });
const padNet = {};
for (const r of recs.filter(r => r.h.type === 'PAD_NET')) { const arr = JSON.parse(r.h.id); padNet[arr[1] + '|' + arr[2] + '|' + arr[3]] = r.d.padNet; }
function rot(px, py, ang) { const a = ang * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return [px * c - py * sn, px * sn + py * c]; }
for (const want of ['J_MCU_L', 'J_MCU_R', 'J_TRIG', 'J_EXP1', 'J_EXP2', 'J_LED', 'J_USB', 'J_PWR']) {
  const c = comps.find(x => x.d === want);
  console.log('\n' + want, 'pos', c.x, c.y, 'angle', c.a);
  const fp = fps[c.fp];
  const pads = fp.recs.filter(r => r.h.type === 'PAD').map(r => {
    const p = r.d; const [dx, dy] = rot(p.centerX, p.centerY, c.a);
    return { num: p.num, x: +(c.x + dx).toFixed(1), y: +(c.y + dy).toFixed(1), net: padNet[c.id + '|' + p.num + '|' + r.h.id] || 'NC', lx: p.centerX, ly: p.centerY, layer: p.layerId };
  }).sort((a, b) => a.num.toString().localeCompare(b.num.toString(), undefined, { numeric: true }));
  for (const p of pads) console.log(` ${p.num}\t(${p.x},${p.y})\t${p.net}\tL${p.layer} local(${p.lx},${p.ly})`);
}
