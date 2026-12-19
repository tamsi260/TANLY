const fs = require('fs');
const p = 'E:/比赛/挑战杯/03_硬件资料/03_光源与PCB设计/02_EDA工程与导出/_route_work/LED驱动板-3_.epru';
const lines = fs.readFileSync(p, 'utf8').split(/\r?\n/);
let docs = [];
let cur = null;
for (const L of lines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  let d;
  try { d = JSON.parse(L.slice(i + 2).replace(/\|\s*$/, '')); } catch (e) { d = null; }
  if (h.type === 'DOCHEAD') { cur = { head: d, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
const pcb = docs.find(x => x.head.docType === 'PCB' && x.head.uuid === '000e899bbf339f4e');
const fpById = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpById[d.head.uuid] = d;
const amap = {};
for (const r of pcb.recs.filter(r => r.h.type === 'ATTR')) { (amap[r.d.parentId] = amap[r.d.parentId] || {})[r.d.key] = r.d.value; }
const comps = pcb.recs.filter(r => r.h.type === 'COMPONENT').map(c => ({
  id: c.h.id, des: amap[c.h.id]?.Designator, fp: amap[c.h.id]?.Footprint,
  x: c.d.x, y: c.d.y, angle: c.d.angle, layer: c.d.layerId,
}));
// padNets map: compId|pinIdSuffix -> net ; ids like {"PAD_NET","compUuid","2","e7"}
const padNetById = {};
for (const r of pcb.recs.filter(r => r.h.type === 'PAD_NET')) {
  let id; try { id = JSON.parse(r.h.id); } catch (e) { id = null; }
  if (id && id.length >= 4) padNetById[id[1] + ':' + id[3]] = r.d.padNet;
}
// Resolve all component pads
const padList = [];
for (const c of comps) {
  const fp = fpById[c.fp];
  if (!fp) { console.log('NO FP', c.des, c.fp); continue; }
  const rad = c.angle * Math.PI / 180;
  const cos = Math.cos(rad), sin = Math.sin(rad);
  for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
    const pinSuffix = r.h.id; // e7 etc.
    let px = r.d.centerX, py = r.d.centerY;
    if (c.layer === 2) { px = -px; }
    const gx = c.x + px * cos - py * sin;
    const gy = c.y + px * sin + py * cos;
    const net = padNetById[c.id + ':' + pinSuffix] ?? r.d.netName ?? '';
    padList.push({ comp: c.des, compId: c.id, num: r.d.num, pin: pinSuffix, x: gx, y: gy, w: r.d.defaultPad?.width || 0, h: r.d.defaultPad?.height || 0, shape: r.d.defaultPad?.padType, layer: c.layer === 2 ? 2 : 1, hole: r.d.hole, net });
  }
}
console.log('resolved pads', padList.length);
const viaPads = pcb.recs.filter(r => r.h.type === 'PAD').map(r => ({ x: r.d.centerX, y: r.d.centerY, net: r.d.netName, w: r.d.defaultPad?.width, hole: r.d.hole?.width, num: r.d.num, id: r.h.id }));
console.log('board-level pads', viaPads.length, 'with netName:', viaPads.filter(v => v.net).length, JSON.stringify(viaPads.slice(0, 6)));
// Line segments
const segs = pcb.recs.filter(r => r.h.type === 'LINE').filter(r => r.d.netName).map(r => ({ net: r.d.netName, layer: r.d.layerId, x1: r.d.startX, y1: r.d.startY, x2: r.d.endX, y2: r.d.endY, w: r.d.width }));
console.log('segs', segs.length);
const netNames = [...new Set([...padList.map(p => p.net), ...viaPads.map(v => v.net), ...segs.map(s => s.net)])].filter(Boolean);
let incomplete = 0, complete = 0;
const report = [];
for (const net of netNames.sort()) {
  const pads = padList.filter(p => p.net === net);
  const vias = viaPads.filter(v => v.net === net);
  const sgs = segs.filter(s => s.net === net);
  // nodes: pads and vias and segment endpoints. Union-find on proximity: endpoint-to-endpoint within 0.5 mil or pad bbox contains endpoint.
  const nodes = [];
  for (const p of pads) nodes.push({ type: 'pad', x: p.x, y: p.y, w: p.w, h: p.h, label: p.comp + '.' + p.num, comp: p.comp });
  for (const v of vias) nodes.push({ type: 'via', x: v.x, y: v.y, w: v.w, h: v.w, label: 'via' });
  const edges = [];
  const parent = nodes.map((_, i) => i);
  const find = i => parent[i] === i ? i : (parent[i] = find(parent[i]));
  const union = (a, b) => { a = find(a); b = find(b); if (a !== b) parent[a] = b; };
  // segment endpoints as graph nodes connected along each segment (also segment crossing is not handled - just endpoints + pad containment)
  const segEndpoints = [];
  for (const s of sgs) {
    // map endpoint to any pad/via whose bbox (rounded) contains point (expand 1 mil)
    const findContaining = (x, y) => {
      const hits = [];
      nodes.forEach((n, i) => { if (Math.abs(x - n.x) <= Math.max(n.w, 8) / 2 + 2 && Math.abs(y - n.y) <= Math.max(n.h, 8) / 2 + 2) hits.push(i); });
      return hits;
    };
    const a = findContaining(s.x1, s.y1), b = findContaining(s.x2, s.y2);
    if (a.length) a.forEach(i => union(i, b.length ? b[0] : i));
    if (b.length) b.forEach(i => union(i, a.length ? a[0] : i));
    if (a.length && b.length) { /* connected through seg */ }
  }
  // segment endpoint chaining within same net (start/end match within 1 mil)
  const epMap = [];
  for (const s of sgs) {
    const e1 = { x: s.x1, y: s.y1 }, e2 = { x: s.x2, y: s.y2 };
    epMap.push(e1, e2);
  }
  for (let i = 0; i < epMap.length; i++) for (let j = i + 1; j < epMap.length; j++) {
    if (Math.abs(epMap[i].x - epMap[j].x) <= 1 && Math.abs(epMap[i].y - epMap[j].y) <= 1) {
      // link endpoint nodes: need a node per endpoint, so treat endpoints as nodes too
    }
  }
  // Simpler: DSU over pads+vias+endpoints
  const N = nodes.length + epMap.length;
  const par = Array.from({ length: N }, (_, i) => i);
  const f = i => par[i] === i ? i : (par[i] = f(par[i]));
  const u = (a, b) => { a = f(a); b = f(b); if (a !== b) par[a] = b; };
  // pad/via internal connections
  for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
    const a = nodes[i], b = nodes[j];
    if (Math.abs(a.x - b.x) <= (Math.max(a.w, 8) + Math.max(b.w, 8)) / 2 && Math.abs(a.y - b.y) <= (Math.max(a.h, 8) + Math.max(b.h, 8)) / 2) u(i, j);
  }
  // endpoints index base = nodes.length
  for (let k = 0; k < epMap.length; k++) {
    const e = epMap[k];
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      if (Math.abs(e.x - n.x) <= Math.max(n.w, 8) / 2 + 2 && Math.abs(e.y - n.y) <= Math.max(n.h, 8) / 2 + 2) u(i, nodes.length + k);
    }
  }
  for (let i = 0; i < epMap.length; i++) for (let j = i + 1; j < epMap.length; j++) {
    if (Math.abs(epMap[i].x - epMap[j].x) <= 1 && Math.abs(epMap[i].y - epMap[j].y) <= 1) u(nodes.length + i, nodes.length + j);
  }
  // segments connect their two endpoints (they are consecutive in epMap: 2k, 2k+1)
  for (let k = 0; k < sgs.length; k++) u(nodes.length + 2 * k, nodes.length + 2 * k + 1);
  const groups = new Map();
  nodes.forEach((n, i) => { const r = f(i); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(n); });
  // pad groups
  const padGroups = new Map();
  nodes.forEach((n, i) => { if (n.type === 'pad') { const r = f(i); if (!padGroups.has(r)) padGroups.set(r, []); padGroups.get(r).push(n); } });
  const ok = padGroups.size <= 1 || pads.length <= 1;
  if (!ok) incomplete++;
  report.push({ net, pads: pads.length, vias: vias.length, segs: sgs.length, padGroups: padGroups.size, ok, groups: [...padGroups.values()].map(g => g.map(n => n.label).join(',')).slice(0, 10) });
}
console.log('nets', netNames.length, 'complete', netNames.length - incomplete, 'incomplete', incomplete);
for (const r of report.filter(r => !r.ok || r.pads > 1)) console.log((r.ok ? 'OK ' : 'BAD') + ' ' + r.net + ' pads=' + r.pads + ' vias=' + r.vias + ' segs=' + r.segs + ' groups=' + r.padGroups + (r.ok ? '' : ' :: ' + JSON.stringify(r.groups)));
fs.writeFileSync('E:/比赛/挑战杯/03_硬件资料/03_光源与PCB设计/02_EDA工程与导出/_route_work/status.json', JSON.stringify({ pads: padList, vias: viaPads, report }, null, 1));
