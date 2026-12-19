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
for (const [fid, name] of [['ea1b81c337718646','U1_ams1117'], ['5322eecf00ae4b0c','J_USB_typeC'], ['2045c626374cc6a4','J_LED'], ['eda49a651927ffa9','J_TRIG'], ['b44b7360e0d23932','PZ254'], ['d21940a0c9140309','U4'], ['d1c8b5e984db83fc','TLV9064']]) {
  const fp = fpByUuid[fid];
  console.log('\n===== FP', name, fid, 'recs', fp ? fp.recs.length : 'MISSING');
  if (!fp) continue;
  for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
    const p = r.d;
    console.log('PAD id', r.h.id, 'num', p.num, 'cx', p.centerX, 'cy', p.centerY, 'padAngle', p.padAngle, 'relAngle', p.relativeAngle, 'layer', p.layerId);
    console.log('  defaultPad', JSON.stringify(p.defaultPad).slice(0, 700));
    console.log('  specialPad', JSON.stringify(p.specialPad).slice(0, 500), 'padOffset', p.padOffsetX, p.padOffsetY, 'hole', JSON.stringify(p.hole));
  }
}
