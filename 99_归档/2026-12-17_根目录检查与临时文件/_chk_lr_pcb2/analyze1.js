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
const pcbRecs = pcb.recs;
const fpByUuid = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpByUuid[d.head.uuid] = d;

// ATTRs by parentId
const attrsByParent = {};
for (const r of pcbRecs.filter(r => r.h.type === 'ATTR')) {
  const p = r.d.parentId;
  (attrsByParent[p] = attrsByParent[p] || []).push(r.d);
}
const comps = pcbRecs.filter(r => r.h.type === 'COMPONENT').map(r => {
  const at = attrsByParent[r.h.id] || [];
  const get = k => { const a = at.find(x => x.key === k); return a ? a.value : null; };
  return { id: r.h.id, x: r.d.x, y: r.d.y, angle: r.d.angle, layerId: r.d.layerId,
    designator: get('Designator'), footprint: get('Footprint'), device: get('Device'),
    deviceName: (() => { try { return JSON.parse(r.d.attrs.DeviceName).name; } catch (e) { return r.d.attrs.DeviceName; } })(),
    fp: r.d.footprintPrimitives };
});
console.log('components', comps.length);
// PAD_NET map: compId + '|' + pinNum + '|' + padSuffix -> padNet
const padNet = {};
for (const r of pcbRecs.filter(r => r.h.type === 'PAD_NET')) {
  const arr = JSON.parse(r.h.id);
  padNet[arr[1] + '|' + arr[2] + '|' + arr[3]] = r.d.padNet;
}

function rot(px, py, ang) {
  const a = ang * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a);
  return [px * c - py * sn, px * sn + py * c];
}
function testTransform(name, fn) {
  let hits = 0, total = 0, near = 0;
  const linesByNet = {};
  for (const r of pcbRecs.filter(r => r.h.type === 'LINE')) (linesByNet[r.d.netName] = linesByNet[r.d.netName] || []).push(r.d);
  for (const c of comps) {
    const fp = fpByUuid[c.footprint];
    if (!fp) continue;
    const pads = fp.recs.filter(r => r.h.type === 'PAD');
    for (const p of pads) {
      const net = padNet[c.id + '|' + p.d.num + '|' + p.h.id];
      if (!net) continue;
      total++;
      const [ax, ay] = fn(p.d.centerX, p.d.centerY, c);
      const x = c.x + ax, y = c.y + ay;
      // look for any line endpoint within 3 mil
      let ok = false;
      for (const d of (linesByNet[net] || [])) {
        const dist = (px, py) => Math.hypot(px - x, py - y);
        if (dist(d.startX, d.startY) < 3 || dist(d.endX, d.endY) < 3) { ok = true; break; }
      }
      if (ok) hits++;
    }
  }
  console.log('TRANSFORM', name, 'hits', hits, '/', total);
}
testTransform('rot+', (x, y, c) => rot(x, y, c.angle));
testTransform('rot-', (x, y, c) => rot(x, -y, c.angle));
testTransform('rot+thenflipY', (x, y, c) => { const [a, b] = rot(x, y, c.angle); return [a, -b]; });
testTransform('rot-', (x, y, c) => { const [a, b] = rot(x, y, -c.angle); return [a, b]; });

console.log('\nCOMPONENTS:');
for (const c of comps) {
  const fp = fpByUuid[c.footprint];
  const pads = fp ? fp.recs.filter(r => r.h.type === 'PAD') : [];
  const pins = pads.map(p => `${p.d.num}:${padNet[c.id + '|' + p.d.num + '|' + p.h.id] || '-'}`).join(' ');
  console.log(`${c.designator}\t(${c.x},${c.y})\tangle ${c.angle}\t${c.deviceName}\tfp=${c.footprint} pads=${pads.length}\t${pins}`);
}
