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
const fpByUuid = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpByUuid[d.head.uuid] = d;
const attrsByParent = {};
for (const r of recs.filter(r => r.h.type === 'ATTR')) { const p = r.d.parentId; (attrsByParent[p] = attrsByParent[p] || []).push(r.d); }
const comps = recs.filter(r => r.h.type === 'COMPONENT').map(r => {
  const at = attrsByParent[r.h.id] || [];
  const get = k => { const a = at.find(x => x.key === k); return a ? a.value : null; };
  return { id: r.h.id, x: r.d.x, y: r.d.y, angle: r.d.angle || 0, layerId: r.d.layerId, designator: get('Designator'), footprint: get('Footprint') };
});
const padNet = {};
for (const r of recs.filter(r => r.h.type === 'PAD_NET')) { const arr = JSON.parse(r.h.id); padNet[arr[1] + '|' + arr[2] + '|' + arr[3]] = r.d.padNet; }
function rot(px, py, ang) { const a = ang * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return [px * c - py * sn, px * sn + py * c]; }
for (const c of comps) {
  if (c.designator === 'U1' || c.designator === 'U2') {
    const fp = fpByUuid[c.footprint];
    console.log('\n== comp', c.designator, c.x, c.y, c.angle, 'fp', c.footprint);
    for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
      const p = r.d; const [dx, dy] = rot(p.centerX, p.centerY, c.angle);
      console.log(' pad', p.num, 'id', r.h.id, 'net', padNet[c.id + '|' + p.num + '|' + r.h.id] || '-', 'center', +(c.x + dx).toFixed(2), +(c.y + dy).toFixed(2), 'def', JSON.stringify(p.defaultPad), 'layer', p.layerId, 'hole', JSON.stringify(p.hole));
    }
  }
}
function dumpNet(net) {
  console.log('\n#### NET', net);
  for (const r of recs) {
    if (r.h.type === 'LINE' && r.d.netName === net) console.log(' LINE layer', r.d.layerId, 'w', r.d.width, `(${r.d.startX},${r.d.startY})->(${r.d.endX},${r.d.endY})`);
    if (r.h.type === 'VIA' && r.d.netName === net) console.log(' VIA', r.d.centerX, r.d.centerY, 'dia', r.d.viaDiameter, 'drill', r.d.holeDiameter);
    if (r.h.type === 'FILL' && r.d.netName === net) console.log(' FILL layer', r.d.layerId, JSON.stringify(r.d.path).slice(0, 200));
  }
  // pads of net
  for (const c of comps) {
    const fp = fpByUuid[c.footprint];
    for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
      const netv = padNet[c.id + '|' + r.d.num + '|' + r.h.id];
      if (netv === net) {
        const p = r.d; const [dx, dy] = rot(p.centerX, p.centerY, c.angle);
        console.log(' PAD', c.designator + '.' + p.num, 'at', +(c.x + dx).toFixed(2), +(c.y + dy).toFixed(2), 'layer', p.layerId, 'size', p.defaultPad.width + 'x' + p.defaultPad.height, 'shape', p.defaultPad.padType, 'hole', p.hole ? JSON.stringify(p.hole) : 'none');
      }
    }
  }
}
for (const net of ['5V', 'USB_VBUS', 'GND', 'VREF_4']) dumpNet(net);
// inspect J_USB footprint
const jusb = comps.find(c => c.designator === 'J_USB');
const fpU = fpByUuid[jusb.footprint];
console.log('\n== J_USB fp', jusb.footprint, 'comp', jusb.x, jusb.y, jusb.angle, 'pads:', fpU.recs.filter(r => r.h.type === 'PAD').length);
for (const r of fpU.recs.filter(r => r.h.type === 'PAD')) {
  const p = r.d;
  console.log('  PAD', p.num, 'id', r.h.id, 'net', padNet[jusb.id + '|' + p.num + '|' + r.h.id] || '-', 'local', p.centerX, p.centerY, 'wh', p.defaultPad.width + 'x' + p.defaultPad.height, 'padType', p.defaultPad.padType, 'layer', p.layerId, 'hole', p.hole ? JSON.stringify(p.hole) : '-', 'plated', p.plated);
}
