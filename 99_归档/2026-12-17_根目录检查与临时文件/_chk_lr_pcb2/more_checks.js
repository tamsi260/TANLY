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
console.log('=== board-level PAD recs ===');
for (const r of recs.filter(r => r.h.type === 'PAD')) console.log(JSON.stringify(r.h), JSON.stringify(r.d).slice(0, 500));
console.log('=== RULE records ===');
for (const r of recs.filter(r => r.h.type === 'RULE')) console.log(r.h.id, JSON.stringify(r.d).slice(0, 300));
console.log('=== RULE_SELECTOR ===');
for (const r of recs.filter(r => r.h.type === 'RULE_SELECTOR')) console.log(r.h.id, JSON.stringify(r.d).slice(0, 300));
console.log('=== per-net line widths ===');
const netW = {};
for (const r of recs.filter(r => r.h.type === 'LINE')) { const d = r.d; const k = d.netName || '<none>'; (netW[k] = netW[k] || {}); const kk = 'L' + d.layerId + ':w' + d.width; netW[k][kk] = (netW[k][kk] || 0) + 1; }
for (const n of ['12V_IN', 'V_COM', '5V', '3V3', 'GND', 'CH1_N', 'CH2_N', 'CH3_N', 'CH4_N', 'CH5_N', 'CH6_N', 'CH7_N', 'ISENSE_1', 'ISENSE_5', 'GATE_1', 'FB_1', 'VREF_1', 'V_DAC', 'USB_VBUS', 'USB_DP', 'USB_DM', 'USART1_TX', 'USART1_RX', 'I2C_SDA', 'I2C_SCL']) console.log(n, JSON.stringify(netW[n] || {}));
console.log('=== strings ===');
for (const r of recs.filter(r => r.h.type === 'STRING')) { const d = r.d; console.log('L' + d.layerId, d.x, d.y, JSON.stringify(d.text), 'size', d.fontSize, 'rot', d.rotation); }
console.log('=== IMAGE ===');
for (const r of recs.filter(r => r.h.type === 'IMAGE')) console.log(JSON.stringify(r.d).slice(0, 400));
console.log('=== components near/over edge (outline 1000,528 - 4937,3677) ===');
// footprint body extents rough from layer48/3/49/7 polylines? just print J_PWR, J_USB pins/outline
const fps = {}; for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fps[d.head.uuid] = d;
const attrsByParent = {}; for (const r of recs.filter(r => r.h.type === 'ATTR')) { (attrsByParent[r.d.parentId] = attrsByParent[r.d.parentId] || []).push(r.d); }
const comps = recs.filter(r => r.h.type === 'COMPONENT').map(r => { const at = attrsByParent[r.h.id] || []; const g = k => { const a = at.find(x => x.key === k); return a ? a.value : null; }; return { d: g('Designator'), fp: g('Footprint'), x: r.d.x, y: r.d.y, a: r.d.angle || 0 }; });
function rot(px, py, ang) { const a = ang * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return [px * c - py * sn, px * sn + py * c]; }
for (const c of comps) {
  const fp = fps[c.fp];
  let minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9;
  for (const r of fp.recs) {
    if (!['PAD', 'POLY', 'FILL', 'LINE'].includes(r.h.type)) continue;
    const d = r.d;
    const coords = [];
    if (r.h.type === 'PAD') { if (d.defaultPad && d.defaultPad.width) { coords.push([d.centerX - d.defaultPad.width / 2, d.centerY - d.defaultPad.height / 2], [d.centerX + d.defaultPad.width / 2, d.centerY + d.defaultPad.height / 2]); } else coords.push([d.centerX, d.centerY]); }
    else if (d.path) { for (const tok of JSON.stringify(d.path).match(/-?\d+(\.\d+)?/g).map(Number)) coords.push([tok, 0]); }
    if (d.path && Array.isArray(d.path)) { const nums = JSON.stringify(d.path).match(/-?\d+(\.\d+)?/g).map(Number); for (let i = 0; i + 1 < nums.length; i += 2) coords.push([nums[i], nums[i + 1]]); }
    for (const [lx, ly] of coords) { const [dx, dy] = rot(lx, ly, c.a); const gx = c.x + dx, gy = c.y + dy; if (gx < minx) minx = gx; if (gx > maxx) maxx = gx; if (gy < miny) miny = gy; if (gy > maxy) maxy = gy; }
  }
  if (maxx > 4937 || minx < 1000 || maxy > 3677 || miny < 528) console.log('EDGE/OVER:', c.d, c.fp, `bbox(${minx.toFixed(0)},${miny.toFixed(0)},${maxx.toFixed(0)},${maxy.toFixed(0)})`, 'pos', c.x, c.y);
}
